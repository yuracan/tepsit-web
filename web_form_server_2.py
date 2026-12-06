from email.message import EmailMessage
from functools import wraps
import os
from pathlib import Path
import re
import smtplib
import ssl
import hmac
from datetime import date

from flask import Flask, flash, redirect, render_template, request, session, url_for
import mysql.connector
from dotenv import load_dotenv
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

load_dotenv(Path(__file__).with_name(".env"))
import DB_tool

app=Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("Configura FLASK_SECRET_KEY nel file .env")


def _leggi_password_smtp():
    password = os.getenv("SMTP_PASSWORD", "").strip()
    host = os.getenv("SMTP_HOST", "").strip().lower()
    if "gmail.com" in host:
        password = re.sub(r"\s+", "", password)
    return password


def _token_conferma(email):
    serializer = URLSafeTimedSerializer(app.secret_key, salt="conferma-email")
    return serializer.dumps(email)


def _invia_email_conferma(email, nome):
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = _leggi_password_smtp()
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


def admin_check(f):
    @wraps(f)
    def check(*args, **kwargs):
        if session.get('token') != 'autorizzato':
            return redirect(url_for('login'))
        if session.get('ruolo') != 'admin':
            return render_template(
                'dashboard.html',
                dati={'persone': DB_tool.visualizza_persone(), 'len': 0, 'voti': []},
                ruolo=session.get('ruolo'),
                filtri_voti={},
                errore="Operazione riservata agli amministratori.",
            ), 403
        return f(*args, **kwargs)
    return check


def anno_scolastico_corrente():
    oggi = date.today()
    if oggi.month >= 9:
        return f"{oggi.year}/{oggi.year + 1}"
    return f"{oggi.year - 1}/{oggi.year}"


def _token_invito(nome, cognome, email, data_nascita, sesso, classe, anno_scolastico, cod_classe):
    serializer = URLSafeTimedSerializer(app.secret_key, salt="invito-registrazione")
    return serializer.dumps({
        "nome": nome,
        "cognome": cognome,
        "email": email,
        "data_nascita": data_nascita,
        "sesso": sesso,
        "classe": classe,
        "anno_scolastico": anno_scolastico,
        "cod_classe": cod_classe,
    })


def _invia_invito_registrazione(nome, cognome, email, data_nascita, sesso, classe, anno_scolastico, cod_classe):
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = _leggi_password_smtp()
    mittente = (os.getenv("SMTP_FROM") or smtp_user).strip()
    porta = int(os.getenv("SMTP_PORT", "587"))
    timeout = int(os.getenv("SMTP_TIMEOUT", "15"))
    usa_ssl = os.getenv("SMTP_USE_SSL", "false").lower() == "true"
    usa_starttls = os.getenv("SMTP_STARTTLS", "true").lower() == "true"

    if not smtp_host or not mittente:
        raise RuntimeError("Configurazione SMTP incompleta nel file .env")
    if smtp_user and not smtp_password:
        raise RuntimeError("SMTP_PASSWORD non configurata nel file .env")

    token = _token_invito(nome, cognome, email, data_nascita, sesso, classe, anno_scolastico, cod_classe)
    link = url_for("completa_registrazione_invito", token=token, _external=True)
    messaggio = EmailMessage()
    messaggio["Subject"] = "Completa la tua registrazione"
    messaggio["From"] = mittente
    messaggio["To"] = email
    messaggio.set_content(
        f"Ciao {nome} {cognome},\n\n"
        f"sei stato invitato alla classe {classe} - {anno_scolastico}. "
        "Per completare la registrazione e scegliere la password apri questo link entro una settimana:\n"
        f"{link}\n\n"
        "Se non hai richiesto questa registrazione, ignora questa email."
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


def _token_reset_password(email):
    serializer = URLSafeTimedSerializer(app.secret_key, salt="reset-password")
    return serializer.dumps(email)


def _invia_email_reset_password(email, nome):
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = _leggi_password_smtp()
    mittente = (os.getenv("SMTP_FROM") or smtp_user).strip()
    porta = int(os.getenv("SMTP_PORT", "587"))
    timeout = int(os.getenv("SMTP_TIMEOUT", "15"))
    usa_ssl = os.getenv("SMTP_USE_SSL", "false").lower() == "true"
    usa_starttls = os.getenv("SMTP_STARTTLS", "true").lower() == "true"

    if not smtp_host or not mittente:
        raise RuntimeError("Configurazione SMTP incompleta nel file .env")
    if smtp_user and not smtp_password:
        raise RuntimeError("SMTP_PASSWORD non configurata nel file .env")

    token = _token_reset_password(email)
    link = url_for("reimposta_password", token=token, _external=True)
    messaggio = EmailMessage()
    messaggio["Subject"] = "Reimposta la tua password"
    messaggio["From"] = mittente
    messaggio["To"] = email
    messaggio.set_content(
        f"Ciao {nome},\n\n"
        "hai richiesto di reimpostare la password del tuo account. "
        "Apri questo link entro un'ora:\n"
        f"{link}\n\n"
        "Se non hai richiesto tu questa operazione, ignora questa email."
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


def _invia_reset_password(email, nome):
    try:
        _invia_email_reset_password(email, nome)
        return True
    except (OSError, RuntimeError, smtplib.SMTPException, ValueError):
        app.logger.exception("Invio email di reimpostazione password non riuscito")
        return False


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
            session.pop('classe_id', None)
            if utente['ruolo'] == 'gestore':
                return redirect(url_for('scegli_classe'))
            return redirect(url_for('dashboard'))
        return render_template('login.html', error=True)

    if session.get('token') == 'autorizzato':
        if session.get('ruolo') == 'gestore' and not session.get('classe_id'):
            return redirect(url_for('scegli_classe'))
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
        codice_professore = request.form.get('codice_professore', '').strip()
        codice_configurato = (
            os.getenv('CODICE_PROFESSORE') or ''
        ).strip()

        email_valida = re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)
        if not nome or not cognome or not email_valida:
            return render_template('registrazione.html', errore="Inserisci nome, cognome ed un indirizzo email valido."), 400
        if len(password) < 8 or len(password) > 128:
            return render_template('registrazione.html', errore="La password deve contenere tra 8 e 128 caratteri."), 400
        if password != conferma_password:
            return render_template('registrazione.html', errore="Le password non coincidono."), 400

        ruolo = 'gestore' if codice_professore else 'base'
        data_nascita = None
        sesso = None

        if ruolo == 'gestore':
            if not codice_configurato:
                return render_template('registrazione.html', errore="La registrazione dei professori non è configurata."), 503
            if not hmac.compare_digest(codice_professore, codice_configurato):
                return render_template('registrazione.html', errore="Codice segreto professore non valido."), 400
        else:
            data_nascita = request.form.get('data_nascita', '').strip()
            sesso = request.form.get('sesso', '').strip().lower()

            try:
                date.fromisoformat(data_nascita)
            except (TypeError, ValueError):
                return render_template('registrazione.html', errore="Inserisci una data di nascita valida."), 400

            if sesso not in {'maschio', 'femmina', 'altro'}:
                return render_template('registrazione.html', errore="Seleziona il sesso."), 400

        try:
            creato = DB_tool.crea_utente(
                nome, cognome, email, password,
                ruolo=ruolo,
                data_nascita=data_nascita,
                sesso=sesso,
                cod_classe=None,
            )
            if not creato:
                utente = DB_tool.utente_in_attesa(email)
                if not utente:
                    return render_template('registrazione.html', errore="Esiste già un account attivo con questa email. Effettua il login."), 400
        except mysql.connector.Error:
            app.logger.exception("Errore durante la registrazione")
            return render_template('registrazione.html', errore="Servizio temporaneamente non disponibile."), 503

        if not _invia_conferma_account(email, nome):
            return render_template('registrazione.html', messaggio="Account creato ma email non inviata. Puoi richiedere un nuovo link."), 503

        tipo_account = "professore" if ruolo == "gestore" else "studente"
        return render_template('registrazione.html', messaggio=f"Registrazione {tipo_account} completata. Controlla la tua email per attivare l'account.")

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
    if session.get('ruolo') == 'gestore' and not session.get('classe_id'):
        return redirect(url_for('scegli_classe'))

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
    filtro_anno = None
    filtro_data_da = request.args.get('v_data_da', '').strip() or None
    filtro_data_a = request.args.get('v_data_a', '').strip() or None
    filtro_classe = request.args.get('v_classe', '').strip()
    if session.get('ruolo') == 'gestore':
        filtro_classe = str(session.get('classe_id') or '')
    else:
        filtro_classe = filtro_classe or None

    try:
        filtro_anno = DB_tool.visualizza_anno_scolastico_piu_recente()
        if not filtro_anno:
            filtro_anno = anno_scolastico_corrente()

        if session.get('ruolo') == 'base':
            filtro_studente_proprio = None
            nome_proprio = session.get('nome')
            cognome_proprio = session.get('cognome')
            professore_id = None
        elif session.get('ruolo') == 'admin':
            filtro_studente_proprio = filtro_studente
            nome_proprio = None
            cognome_proprio = None
            professore_id = None
        else:
            filtro_studente_proprio = filtro_studente
            nome_proprio = None
            cognome_proprio = None
            professore_id = session.get('utente_id')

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
            professore_id,
            filtro_classe,
        )
    except mysql.connector.Error:
        app.logger.exception("Errore durante la lettura dei voti")
        voti = []

    voti_per_materia = {}
    medie_per_materia = {}
    media_totale = None
    if session.get('ruolo') == 'base':
        totale_pesato = 0.0
        somma_pesi = 0.0

        for voto in voti:
            materia = voto['materia']
            voti_per_materia.setdefault(materia, []).append(voto)

            try:
                valore = float(voto['voto'])
                peso = float(voto['peso'])
            except (TypeError, ValueError):
                continue

            if peso <= 0:
                peso = 1.0
            totale_pesato += valore * peso
            somma_pesi += peso

            medie_per_materia.setdefault(materia, {'totale': 0.0, 'pesi': 0.0})
            medie_per_materia[materia]['totale'] += valore * peso
            medie_per_materia[materia]['pesi'] += peso

        if somma_pesi:
            media_totale = round(totale_pesato / somma_pesi, 2)

        for materia, dati_media in medie_per_materia.items():
            if dati_media['pesi']:
                medie_per_materia[materia] = round(
                    dati_media['totale'] / dati_media['pesi'],
                    2,
                )

    materie_professore = []
    studenti_professore = []
    classi_professore = []
    anno_corrente = anno_scolastico_corrente()
    if session.get('ruolo') == 'gestore':
        try:
            materie_professore = DB_tool.visualizza_materie_professore(session.get('utente_id'))
            studenti_professore = DB_tool.visualizza_studenti_professore(session.get('utente_id'), anno_corrente)
            classi_professore = DB_tool.visualizza_classi_professore(session.get('utente_id'), anno_corrente)
        except mysql.connector.Error:
            app.logger.exception("Errore durante il caricamento delle assegnazioni del professore")

    return render_template(
        'dashboard.html',
        dati={
            'persone': db,
            'len': len(db),
            'voti': voti,
            'voti_per_materia': voti_per_materia,
            'medie_per_materia': medie_per_materia,
            'media_totale': media_totale,
            'classi_professore': classi_professore,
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
            'classe': filtro_classe or '',
        },
    )


@app.route('/modulo')
@login_check
@gestore_check
def form():
    anno_corrente = anno_scolastico_corrente()
    try:
        classi = DB_tool.visualizza_classi(anno_corrente)
    except mysql.connector.Error:
        app.logger.exception("Errore durante la lettura delle classi")
        classi = []
    return render_template(
        'modulo.html',
        ruolo=session.get('ruolo'),
        classi=classi,
        anno_scolastico=anno_corrente,
    )


@app.route('/informativa')
def info():
    return render_template('informativa.html')


@app.route('/submit', methods=['POST'])
@login_check
@gestore_check
def data():
    nome = request.form.get('nome', '').strip()
    cognome = request.form.get('cognome', '').strip()
    email = request.form.get('email', '').strip().lower()
    classe = request.form.get('classe', '').strip()
    anno_scolastico = request.form.get('anno_scolastico', '').strip()
    data_nascita = request.form.get('data_nascita', '').strip()
    sesso = request.form.get('sesso', '').strip().lower()

    email_valida = re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email)
    if not nome or not cognome or not email_valida:
        return render_template(
            'modulo.html',
            errore="Inserisci nome, cognome ed un indirizzo email valido.",
            ruolo=session.get('ruolo'),
            classi=DB_tool.visualizza_classi(anno_scolastico or anno_scolastico_corrente()),
            anno_scolastico=anno_scolastico or anno_scolastico_corrente(),
        ), 400

    try:
        date.fromisoformat(data_nascita)
    except (TypeError, ValueError):
        return render_template(
            'modulo.html', errore="Inserisci una data di nascita valida.",
            ruolo=session.get('ruolo'),
            classi=DB_tool.visualizza_classi(anno_scolastico or anno_scolastico_corrente()),
            anno_scolastico=anno_scolastico or anno_scolastico_corrente(),
        ), 400

    if sesso not in {'maschio', 'femmina', 'altro'}:
        return render_template(
            'modulo.html', errore="Seleziona il sesso.",
            ruolo=session.get('ruolo'),
            classi=DB_tool.visualizza_classi(anno_scolastico or anno_scolastico_corrente()),
            anno_scolastico=anno_scolastico or anno_scolastico_corrente(),
        ), 400

    if not anno_scolastico:
        anno_scolastico = anno_scolastico_corrente()

    try:
        classe_trovata = DB_tool.risolvi_classe(classe, anno_scolastico)
    except mysql.connector.Error:
        app.logger.exception("Errore durante la verifica della classe")
        return render_template(
            'modulo.html',
            errore="Servizio temporaneamente non disponibile.",
            ruolo=session.get('ruolo'),
            classi=DB_tool.visualizza_classi(anno_scolastico),
            anno_scolastico=anno_scolastico,
        ), 503

    if not classe_trovata:
        return render_template(
            'modulo.html',
            errore="Classe non trovata nell'anno scolastico selezionato.",
            ruolo=session.get('ruolo'),
            classi=DB_tool.visualizza_classi(anno_scolastico),
            anno_scolastico=anno_scolastico,
        ), 400

    try:
        _invia_invito_registrazione(
            nome,
            cognome,
            email,
            data_nascita,
            sesso,
            classe_trovata['classe'],
            classe_trovata['anno_scolastico'],
            classe_trovata['ID'],
        )
    except (OSError, RuntimeError, smtplib.SMTPException, ValueError):
        app.logger.exception("Invio invito registrazione non riuscito")
        return render_template(
            'modulo.html',
            errore="Invito non inviato. Controlla la configurazione email e riprova.",
            ruolo=session.get('ruolo'),
            classi=DB_tool.visualizza_classi(anno_scolastico),
            anno_scolastico=anno_scolastico,
        ), 503

    return render_template(
        'modulo.html',
        messaggio=f"Invito inviato a {email}. Classe {classe_trovata['classe']} - {anno_scolastico}. Il link sarà valido per una settimana.",
        ruolo=session.get('ruolo'),
        classi=DB_tool.visualizza_classi(anno_scolastico),
        anno_scolastico=anno_scolastico,
    )


@app.route('/completa-registrazione/<token>', methods=['GET', 'POST'])
def completa_registrazione_invito(token):
    serializer = URLSafeTimedSerializer(app.secret_key, salt="invito-registrazione")
    try:
        dati = serializer.loads(token, max_age=7 * 24 * 60 * 60)
    except SignatureExpired:
        return render_template(
            'conferma_email.html',
            messaggio="Il link è scaduto. Chiedi al gestore di inviarti un nuovo invito.",
            scaduto=True,
        ), 400
    except BadSignature:
        return render_template(
            'conferma_email.html',
            messaggio="Il link di invito non è valido.",
        ), 400

    if request.method == 'POST':
        password = request.form.get('password', '')
        conferma_password = request.form.get('conferma_password', '')

        if len(password) < 8 or len(password) > 128:
            return render_template('completa_registrazione.html', dati=dati, errore="La password deve contenere tra 8 e 128 caratteri."), 400
        if password != conferma_password:
            return render_template('completa_registrazione.html', dati=dati, errore="Le password non coincidono."), 400

        try:
            creato = DB_tool.completa_registrazione(
                dati["nome"], dati["cognome"], dati["email"], password,
                dati["data_nascita"], dati["sesso"], dati["cod_classe"],
            )
        except mysql.connector.Error:
            app.logger.exception("Errore durante il completamento dell'invito")
            return render_template(
                'completa_registrazione.html',
                dati=dati,
                errore="Servizio temporaneamente non disponibile.",
            ), 503

        if not creato:
            return render_template(
                'conferma_email.html',
                messaggio="Esiste già un account attivo con questa email.",
            ), 400
        return render_template(
            'conferma_email.html',
            messaggio="Registrazione completata. Ora puoi accedere.",
            confermato=True,
        )

    return render_template('completa_registrazione.html', dati=dati)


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


@app.route('/voti/aggiungi', methods=['GET', 'POST'])
@login_check
def aggiungi_voto():
    if session.get('ruolo') != 'gestore':
        flash("Operazione riservata ai professori.", "errore")
        return redirect(url_for('dashboard'))

    if request.method == 'GET':
        anno_corrente = anno_scolastico_corrente()
        try:
            materie_professore = DB_tool.visualizza_materie_professore(session.get('utente_id'))
            studenti_professore = DB_tool.visualizza_studenti_professore(session.get('utente_id'), anno_corrente)
            voti = DB_tool.visualizza_voti(
                professore_id=session.get('utente_id'),
                anno_scolastico=anno_corrente
            )
        except mysql.connector.Error:
            app.logger.exception("Errore durante il caricamento della pagina dei voti")
            materie_professore = []
            studenti_professore = []
            voti = []

        return render_template(
            'aggiungi_voto.html',
            ruolo=session.get('ruolo'),
            materie=materie_professore,
            studenti=studenti_professore,
            anno_scolastico_corrente=anno_corrente
        )

    try:
        aggiunto, messaggio = DB_tool.inserisci_voto(
            session.get('utente_id'),
            request.form.get('studente_id'),
            request.form.get('materia_id'),
            request.form.get('voto'),
            request.form.get('tipologia', '').strip().lower(),
            request.form.get('peso', '1'),
            request.form.get('periodo', '').strip().lower(),
            request.form.get('data_voto', '').strip(),
            request.form.get('descrizione', '').strip(),
            anno_scolastico_corrente(),
        )
    except mysql.connector.Error:
        app.logger.exception("Errore durante l'inserimento del voto")
        flash("Errore durante il salvataggio del voto.", "errore")
        return redirect(url_for('aggiungi_voto'))

    flash(messaggio, "successo" if aggiunto else "errore")
    return redirect(url_for('aggiungi_voto'))


@app.route('/seleziona-classe', methods=['GET', 'POST'])
@login_check
@gestore_check
def scegli_classe():
    if session.get('classe_id'):
        session.pop('classe_id', None)

    anno_corrente = anno_scolastico_corrente()

    try:
        classi = DB_tool.visualizza_classi_professore(session.get('utente_id'), anno_corrente)
    except mysql.connector.Error:
        app.logger.exception("Errore durante il caricamento delle classi del professore")
        classi = []

    if request.method == 'POST':
        classe_id = request.form.get('classe_id', '').strip()
        classi_ids = {str(classe['ID']) for classe in classi}
        if classe_id not in classi_ids:
            return render_template(
                'seleziona_classe.html',
                classi=classi,
                anno_scolastico=anno_corrente,
                errore="Seleziona una classe valida.",
            ), 400

        session['classe_id'] = int(classe_id)
        return redirect(url_for('dashboard', v_classe=classe_id))

    return render_template(
        'seleziona_classe.html',
        classi=classi,
        anno_scolastico=anno_corrente,
    )


@app.route('/password-dimenticata', methods=['GET', 'POST'])
def password_dimenticata():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        try:
            utente = DB_tool.trova_utente_attivo(email)
        except mysql.connector.Error:
            app.logger.exception("Errore durante la richiesta di reset password")
            return render_template(
                'password_dimenticata.html',
                errore="Servizio temporaneamente non disponibile.",
            ), 503

        if utente:
            if not _invia_reset_password(email, utente['nome']):
                return render_template(
                    'password_dimenticata.html',
                    errore="Non è stato possibile inviare l'email. Controlla la configurazione SMTP.",
                ), 503

        return render_template(
            'password_dimenticata.html',
            messaggio="Se l'account esiste, riceverai un link per reimpostare la password.",
        )

    return render_template('password_dimenticata.html')


@app.route('/reimposta-password/<token>', methods=['GET', 'POST'])
def reimposta_password(token):
    serializer = URLSafeTimedSerializer(app.secret_key, salt="reset-password")
    try:
        email = serializer.loads(token, max_age=60 * 60)
    except SignatureExpired:
        return render_template(
            'reimposta_password.html',
            messaggio="Il link è scaduto. Richiedi un nuovo link.",
            scaduto=True,
        ), 400
    except BadSignature:
        return render_template(
            'reimposta_password.html',
            messaggio="Il link di reimpostazione non è valido.",
        ), 400

    if request.method == 'POST':
        password = request.form.get('password', '')
        conferma_password = request.form.get('conferma_password', '')

        if len(password) < 8 or len(password) > 128:
            return render_template(
                'reimposta_password.html',
                token=token,
                errore="La password deve contenere tra 8 e 128 caratteri.",
            ), 400
        if password != conferma_password:
            return render_template(
                'reimposta_password.html',
                token=token,
                errore="Le password non coincidono.",
            ), 400

        try:
            aggiornata = DB_tool.reimposta_password(email, password)
        except mysql.connector.Error:
            app.logger.exception("Errore durante il reset della password")
            return render_template(
                'reimposta_password.html',
                token=token,
                errore="Servizio temporaneamente non disponibile.",
            ), 503

        if not aggiornata:
            return render_template(
                'reimposta_password.html',
                messaggio="Account non trovato oppure non attivo.",
            ), 400

        return render_template(
            'conferma_email.html',
            messaggio="Password aggiornata correttamente. Ora puoi accedere.",
            confermato=True,
        )

    return render_template('reimposta_password.html', token=token)


@app.route('/amministrazione', methods=['GET', 'POST'])
@login_check
@admin_check
def amministrazione():
    anno_corrente = anno_scolastico_corrente()

    if request.method == 'POST':
        try:
            for studente in DB_tool.visualizza_studenti_amministrazione():
                campo = f"classe_studente_{studente['ID']}"
                if campo in request.form:
                    DB_tool.assegna_studente_classe(studente['ID'], request.form.get(campo) or None)

            for professore in DB_tool.visualizza_professori_amministrazione():
                professore_id = professore['ID']
                classi_ids = request.form.getlist(f"classi_professore_{professore_id}")
                materie_ids = request.form.getlist(f"materie_professore_{professore_id}")
                DB_tool.aggiorna_assegnazioni_professore(professore_id, classi_ids, materie_ids)
        except mysql.connector.Error:
            app.logger.exception("Errore durante il salvataggio delle assegnazioni")
            flash("Errore durante il salvataggio delle assegnazioni.", "errore")
        else:
            flash("Assegnazioni aggiornate correttamente.", "successo")
        return redirect(url_for('amministrazione'))

    try:
        studenti = DB_tool.visualizza_studenti_amministrazione()
        professori = DB_tool.visualizza_professori_amministrazione()
        classi = DB_tool.visualizza_classi()
        materie = DB_tool.visualizza_materie()
        assegnazioni = {}
        for professore in professori:
            classi_ids, materie_ids = DB_tool.assegnazione_professore(professore['ID'])
            assegnazioni[professore['ID']] = {
                'classi': classi_ids,
                'materie': materie_ids,
            }
    except mysql.connector.Error:
        app.logger.exception("Errore durante il caricamento della pagina amministrazione")
        studenti, professori, classi, materie, assegnazioni = [], [], [], {}, {}

    return render_template(
        'amministrazione.html',
        ruolo=session.get('ruolo'),
        studenti=studenti,
        professori=professori,
        classi=classi,
        materie=materie,
        assegnazioni=assegnazioni,
        anno_scolastico=anno_corrente,
    )


@app.route('/voti/<int:voto_id>/modifica', methods=['GET', 'POST'])
@login_check
@admin_check
def modifica_voto(voto_id):
    if request.method == 'POST':
        modificato, messaggio = DB_tool.modifica_voto(
            voto_id,
            request.form.get('voto'),
            request.form.get('tipologia', '').strip().lower(),
            request.form.get('peso', '1'),
            request.form.get('periodo', '').strip().lower(),
            request.form.get('data_voto', '').strip(),
            request.form.get('descrizione', '').strip(),
        )
        flash(messaggio, "successo" if modificato else "errore")
        return redirect(url_for('dashboard'))

    voto = DB_tool.visualizza_voto(voto_id)
    if not voto:
        flash("Voto non trovato.", "errore")
        return redirect(url_for('dashboard'))
    return render_template('modifica_voto.html', voto=voto, ruolo=session.get('ruolo'), oggi=date.today().isoformat())


if __name__ == '__main__':
    app.run(host='0.0.0.0', debug=True)