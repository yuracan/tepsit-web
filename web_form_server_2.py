from email.message import EmailMessage
from functools import wraps
import os
from pathlib import Path
import re
import smtplib
import ssl

from flask import Flask, redirect, render_template, request, session, url_for
import mysql.connector
from dotenv import load_dotenv
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

load_dotenv(Path(__file__).with_name(".env"))
import DB_tool

app=Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("Configura FLASK_SECRET_KEY nel file .env")


def _token_conferma(email):
    serializer = URLSafeTimedSerializer(app.secret_key, salt="conferma-email")
    return serializer.dumps(email)


def _invia_email_conferma(email, nome):
    smtp_host = os.getenv("SMTP_HOST")
    smtp_user = os.getenv("SMTP_USER")
    smtp_password = os.getenv("SMTP_PASSWORD")
    mittente = os.getenv("SMTP_FROM") or smtp_user
    porta = int(os.getenv("SMTP_PORT", "587"))
    usa_ssl = os.getenv("SMTP_USE_SSL", "false").lower() == "true"
    usa_starttls = os.getenv("SMTP_STARTTLS", "true").lower() == "true"

    if not smtp_host or not mittente:
        raise RuntimeError("Configurazione SMTP incompleta nel file .env")

    token = _token_conferma(email)
    link = url_for("conferma_email", token=token, _external=True)
    messaggio = EmailMessage()
    messaggio["Subject"] = "Conferma il tuo account"
    messaggio["From"] = mittente
    messaggio["To"] = email
    messaggio.set_content(
        f"Ciao {nome},\n\n"
        "per attivare il tuo account apri questo link entro 24 ore:\n"
        f"{link}\n\n"
        "Se non hai richiesto la registrazione, ignora questa email."
    )

    contesto_ssl = ssl.create_default_context()
    if usa_ssl:
        with smtplib.SMTP_SSL(smtp_host, porta, context=contesto_ssl) as server:
            if smtp_user:
                server.login(smtp_user, smtp_password or "")
            server.send_message(messaggio)
    else:
        with smtplib.SMTP(smtp_host, porta) as server:
            if usa_starttls:
                server.starttls(context=contesto_ssl)
            if smtp_user:
                server.login(smtp_user, smtp_password or "")
            server.send_message(messaggio)


def _invia_conferma_account(email, nome):
    try:
        _invia_email_conferma(email, nome)
        return True
    except (OSError, RuntimeError, smtplib.SMTPException, ValueError):
        app.logger.exception("Invio email di conferma non riuscito")
        return False


def login_check(f):
    @wraps(f)
    def check(*args, **kwargs):
        if session.get('token') != 'autorizzato':
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return check


@app.route('/')
def root():
    return redirect(url_for('login'))


@app.route('/login',methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        try:
            utente = DB_tool.autentica_utente(email, password)
        except (mysql.connector.Error, RuntimeError):
            app.logger.exception("Errore durante l'autenticazione")
            return render_template(
                'login.html',
                error=True,
                messaggio="Servizio temporaneamente non disponibile",
            ), 503
        if utente:
            session.clear()
            session['token'] = 'autorizzato'
            session['utente_id'] = utente['ID']
            session['ruolo'] = utente['ruolo']
            return redirect(url_for('dashboard'))
        return render_template('login.html', error=True)

    if session.get('token') == 'autorizzato':
        return redirect(url_for('dashboard'))

    return render_template('login.html')


@app.route('/registrazione', methods=['GET', 'POST'])
def registrazione():
    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        cognome = request.form.get('cognome', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        conferma_password = request.form.get('conferma_password', '')

        email_valida = re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)
        if not nome or not cognome or not email_valida:
            return render_template(
                'registrazione.html',
                errore="Inserisci nome, cognome ed un indirizzo email valido.",
            ), 400
        if len(password) < 8 or len(password) > 128:
            return render_template(
                'registrazione.html',
                errore="La password deve contenere tra 8 e 128 caratteri.",
            ), 400
        if password != conferma_password:
            return render_template(
                'registrazione.html', errore="Le password non coincidono."
            ), 400

        try:
            creato = DB_tool.crea_utente(nome, cognome, email, password, ruolo="base")
            utente = {"nome": nome}
            if not creato:
                utente = DB_tool.utente_in_attesa(email)
                if not utente:
                    return render_template(
                        'registrazione.html',
                        errore="Esiste già un account attivo con questa email. Effettua il login.",
                    ), 400
        except mysql.connector.Error:
            app.logger.exception("Errore durante la registrazione")
            return render_template(
                'registrazione.html',
                errore="Servizio temporaneamente non disponibile.",
            ), 503

        if not _invia_conferma_account(email, utente["nome"]):
            return render_template(
                'registrazione.html',
                messaggio="Account creato ma email non inviata. Puoi richiedere un nuovo link.",
            ), 503
        return render_template(
            'registrazione.html',
            messaggio="Registrazione completata. Controlla la tua email per attivare l'account.",
        )

    return render_template('registrazione.html')


@app.route('/rinvia-conferma', methods=['GET', 'POST'])
def rinvia_conferma():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        try:
            utente = DB_tool.utente_in_attesa(email)
        except mysql.connector.Error:
            app.logger.exception("Errore durante la richiesta di conferma")
            return render_template(
                'rinvia_conferma.html',
                errore="Servizio temporaneamente non disponibile.",
            ), 503

        if utente:
            _invia_conferma_account(email, utente["nome"])
        return render_template(
            'rinvia_conferma.html',
            messaggio="Se l'account esiste ed è in attesa, riceverai un nuovo link via email.",
        )

    return render_template('rinvia_conferma.html')


@app.route('/conferma-email/<token>')
def conferma_email(token):
    serializer = URLSafeTimedSerializer(app.secret_key, salt="conferma-email")
    try:
        email = serializer.loads(token, max_age=24 * 60 * 60)
    except SignatureExpired:
        return render_template(
            'conferma_email.html',
            messaggio="Il link è scaduto. Richiedi una nuova email di conferma.",
            scaduto=True,
        ), 400
    except BadSignature:
        return render_template(
            'conferma_email.html', messaggio="Il link di conferma non è valido."
        ), 400

    try:
        attivato = DB_tool.attiva_utente(email)
    except mysql.connector.Error:
        app.logger.exception("Errore durante l'attivazione dell'account")
        return render_template(
            'conferma_email.html',
            messaggio="Servizio temporaneamente non disponibile. Riprova più tardi.",
        ), 503

    if attivato:
        return render_template(
            'conferma_email.html',
            messaggio="Email confermata. Ora puoi accedere.",
            confermato=True,
        )
    return render_template(
        'conferma_email.html',
        messaggio="Account già attivato oppure non trovato. Prova ad accedere.",
    )


@app.route('/dashboard')
@login_check
def dashboard():
    nome = request.args.get('nome', '').strip() or None
    sesso = request.args.get('sesso', '').strip() or None
    data_da = request.args.get('data_da', '').strip() or None
    data_a = request.args.get('data_a', '').strip() or None
    
    if nome==None and sesso==None and data_da==None and data_a==None:
        db=DB_tool.visualizza_persone()
    else:
        db=DB_tool.cerca_persone(nome,sesso,data_da,data_a)

    return render_template(
        'dashboard.html',
        dati={
            'persone': db,
            'len': len(db)
        }
    )
        

@app.route('/modulo')
@login_check
def form():
    return render_template('modulo.html')


@app.route('/informativa')
@login_check
def info():
    return render_template('informativa.html')


@app.route('/submit',methods=['POST'])
@login_check
def data():
    nome = request.form.get('nome', '')
    data_nascita = request.form.get('data', '')
    sesso = request.form.get('sesso', '')
    cod_classe = request.form.get('cod_classe', '')

    try:
        inserito, messaggio = DB_tool.inserisci_persona(
            nome,
            data_nascita,
            sesso,
            cod_classe,
        )
    except (mysql.connector.Error, RuntimeError):
        app.logger.exception("Errore durante l'inserimento dello studente")
        return render_template(
            'modulo.html',
            errore="Impossibile inserire lo studente. Controlla i dati e riprova.",
        ), 503

    if not inserito:
        return render_template('modulo.html', errore=messaggio), 400

    session['riepilogo'] = {
        'nome': nome,
        'data': data_nascita,
        'sesso': sesso,
    }
    return redirect(url_for('dashboard'))


@app.route('/riepilogo')
@login_check
def riepilogo():
    return render_template('riepilogo.html', dati=session.get('riepilogo', {}))


@app.route('/logout', methods=['POST', 'GET'])
@login_check
def logout():
    session.clear()
    return redirect(url_for('login'))


if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=os.getenv('FLASK_DEBUG', '').lower() == 'true')