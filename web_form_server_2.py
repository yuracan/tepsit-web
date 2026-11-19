from email.message import EmailMessage
from functools import wraps
import os
from pathlib import Path
import re
import smtplib
import ssl
import hmac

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
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "").strip()
    mittente = (os.getenv("SMTP_FROM") or smtp_user).strip()
    porta = int(os.getenv("SMTP_PORT", "587"))
    timeout = int(os.getenv("SMTP_TIMEOUT", "15"))
    usa_ssl = os.getenv("SMTP_USE_SSL", "false").lower() == "true"
    usa_starttls = os.getenv("SMTP_STARTTLS", "true").lower() == "true"

    if not smtp_host or not mittente:
        raise RuntimeError("Configurazione SMTP incompleta nel file .env")
    if smtp_user and not smtp_password:
        raise RuntimeError("SMTP_PASSWORD non configurata nel file .env")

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
        with smtplib.SMTP_SSL(smtp_host, porta, timeout=timeout, context=contesto_ssl) as server:
            if smtp_user:
                server.login(smtp_user, smtp_password)
            server.send_message(messaggio)
    else:
        with smtplib.SMTP(smtp_host, porta, timeout=timeout) as server:
            if usa_starttls:
                server.starttls(context=contesto_ssl)
            if smtp_user:
                server.login(smtp_user, smtp_password)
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


def gestore_check(f):
    @wraps(f)
    def check(*args, **kwargs):
        if session.get('token') != 'autorizzato':
            return redirect(url_for('login'))
        if session.get('ruolo') != 'gestore':
            return render_template(
                'dashboard.html',
                dati={'persone': DB_tool.visualizza_persone(), 'len': 0},
                errore="Operazione riservata ai gestori.",
            ), 403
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
            session['nome'] = utente['nome']
            session['cognome'] = utente['cognome']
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
        codice_gestore = request.form.get('codice_gestore', '').strip()
        codice_configurato = os.getenv('CODICE_GESTORE', '').strip()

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
            if codice_gestore:
                if not codice_configurato:
                    return render_template(
                        'registrazione.html',
                        errore="La registrazione come gestore non è configurata.",
                    ), 503
                if not hmac.compare_digest(codice_gestore, codice_configurato):
                    return render_template(
                        'registrazione.html',
                        errore="Codice segreto gestore non valido.",
                    ), 400
                ruolo_registrazione = 'gestore'
            else:
                ruolo_registrazione = 'base'

            creato = DB_tool.crea_utente(nome, cognome, email, password, ruolo=ruolo_registrazione)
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

    filtro_studente = request.args.get('v_studente', '').strip() or None
    filtro_materia = request.args.get('v_materia', '').strip() or None
    filtro_tipologia = request.args.get('v_tipologia', '').strip() or None
    filtro_periodo = request.args.get('v_periodo', '').strip() or None
    filtro_anno = request.args.get('v_anno', '').strip() or None
    filtro_data_da = request.args.get('v_data_da', '').strip() or None
    filtro_data_a = request.args.get('v_data_a', '').strip() or None

    try:
        if session.get('ruolo') == 'base':
            filtro_studente_proprio = None
            nome_proprio = session.get('nome')
            cognome_proprio = session.get('cognome')
        else:
            filtro_studente_proprio = filtro_studente
            nome_proprio = None
            cognome_proprio = None

        voti = DB_tool.visualizza_voti(
            filtro_studente_proprio,
            filtro_materia,
            filtro_tipologia,
            filtro_periodo,
            filtro_anno,
            filtro_data_da,
            filtro_data_a,
            nome_proprio,
            cognome_proprio,
        )
    except mysql.connector.Error:
        app.logger.exception("Errore durante la lettura dei voti")
        voti = []

    return render_template(
        'dashboard.html',
        dati={
            'persone': db,
            'len': len(db),
            'voti': voti,
        },
        ruolo=session.get('ruolo'),
        filtri_voti={
            'studente': filtro_studente or '',
            'materia': filtro_materia or '',
            'tipologia': filtro_tipologia or '',
            'periodo': filtro_periodo or '',
            'anno': filtro_anno or '',
            'data_da': filtro_data_da or '',
            'data_a': filtro_data_a or '',
        },
    )


@app.route('/modulo')
@login_check
@gestore_check
def form():
    return render_template('modulo.html', ruolo=session.get('ruolo'))


@app.route('/informativa')
@login_check
def info():
    return render_template('informativa.html')


@app.route('/submit', methods=['POST'])
@login_check
@gestore_check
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


@app.route('/studenti/<int:persona_id>/modifica', methods=['POST'])
@login_check
@gestore_check
def modifica_persona(persona_id):
    try:
        modificato, messaggio = DB_tool.modifica_persona(
            persona_id,
            request.form.get('nome', ''),
            request.form.get('data_nascita', ''),
            request.form.get('sesso', ''),
            request.form.get('cod_classe', ''),
        )
    except mysql.connector.Error:
        app.logger.exception("Errore durante la modifica dello studente")
        return redirect(url_for('dashboard'))

    if not modificato:
        return render_template(
            'dashboard.html',
            dati={'persone': DB_tool.visualizza_persone(), 'len': 0},
            ruolo=session.get('ruolo'),
            errore=messaggio,
        ), 400
    return redirect(url_for('dashboard'))


@app.route('/studenti/<int:persona_id>/elimina', methods=['POST'])
@login_check
@gestore_check
def elimina_persona(persona_id):
    try:
        DB_tool.elimina_persona(persona_id)
    except mysql.connector.Error:
        app.logger.exception("Errore durante l'eliminazione dello studente")
    return redirect(url_for('dashboard'))


@app.route('/utenti')
@login_check
@gestore_check
def utenti():
    try:
        elenco = DB_tool.visualizza_utenti_base()
    except mysql.connector.Error:
        app.logger.exception("Errore durante la lettura degli utenti")
        elenco = []
    return render_template(
        'utenti.html',
        utenti=elenco,
        ruolo=session.get('ruolo'),
    )


@app.route('/utenti/<int:utente_id>/modifica', methods=['POST'])
@login_check
@gestore_check
def modifica_utente(utente_id):
    ruolo_richiesto = request.form.get('ruolo', 'base').strip().lower()
    if session.get('ruolo') == 'gestore':
        utenti_base = DB_tool.visualizza_utenti_base()
        if not any(utente['ID'] == utente_id for utente in utenti_base):
            return "Un gestore può modificare soltanto utenti base.", 403
        ruolo_richiesto = 'base'

    try:
        modificato = DB_tool.modifica_utente(
            utente_id,
            request.form.get('nome', ''),
            request.form.get('cognome', ''),
            request.form.get('email', ''),
            ruolo_richiesto,
            request.form.get('attivo') == '1',
            request.form.get('password') or None,
        )
    except mysql.connector.Error:
        app.logger.exception("Errore durante la modifica dell'utente")
        return redirect(url_for('utenti'))

    return redirect(url_for('utenti'))


@app.route('/utenti/<int:utente_id>/elimina', methods=['POST'])
@login_check
@gestore_check
def elimina_utente(utente_id):
    try:
        if session.get('ruolo') == 'gestore':
            utenti = DB_tool.visualizza_utenti_base()
            if not any(utente['ID'] == utente_id for utente in utenti):
                return "Un gestore può eliminare soltanto utenti base.", 403
        DB_tool.elimina_utente(utente_id)
    except mysql.connector.Error:
        app.logger.exception("Errore durante l'eliminazione dell'utente")
    return redirect(url_for('utenti'))


@app.route('/logout', methods=['POST', 'GET'])
@login_check
def logout():
    session.clear()
    return redirect(url_for('login'))


if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True)