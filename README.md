# tepsit-web

Applicazione web sviluppata con Flask per la gestione di utenti e dati anagrafici tramite database MySQL.

## Funzionalità

- Registrazione utenti con nome, cognome, email e password
- Conferma dell'account tramite email
- Invio di un nuovo link di conferma
- Login e logout con sessioni Flask
- Password utente criptate con scrypt
- Migrazione automatica delle vecchie password in chiaro verso hash scrypt
- Ruoli utente `base` e `gestore`
- Dashboard con elenco degli studenti
- Filtri per nome, sesso e data di nascita
- Pagina per l'inserimento dei dati anagrafici
- Riepilogo dei dati inseriti
- Informativa
- Prevenzione delle SQL injection tramite query parametrizzate

## Tecnologie utilizzate

- Python
- Flask
- MySQL
- mysql-connector-python
- python-dotenv
- itsdangerous
- Werkzeug
- HTML e CSS

## Struttura del progetto

```text
tepsit-web/
├── DB_tool.py              Funzioni per database e autenticazione
├── web_form_server_2.py    Applicazione Flask e route
├── .env.example            Modello della configurazione ambiente
├── requirements.txt        Dipendenze Python
├── static/                 Fogli di stile CSS
├── templates/              Template HTML
└── README.md
```

## Requisiti

- Python 3.10 o superiore
- MySQL
- Un account email con accesso SMTP

## Installazione

1. Entrare nella cartella del progetto:

```bash
cd tepsit-web-1
```

2. Creare e attivare un ambiente virtuale:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

3. Installare le dipendenze:

```bash
pip install -r requirements.txt
```

4. Creare il file `.env` a partire dall'esempio:

```bash
cp .env.example .env
```

5. Modificare `.env` inserendo i dati reali del database, di Flask e del server email.

## Configurazione database

Il database deve contenere almeno queste tabelle:

- `Studenti`: nome, cognome, data_nascita, sesso e `cod_Classe`
- `Utenti`: nome, cognome, email, password_hash, ruolo e stato `attivo`

Le credenziali MySQL vengono lette dalle seguenti variabili:

```dotenv
DB_HOST=indirizzo_database
DB_USER=utente_mysql
DB_PASSWORD=password_mysql
DB_NAME=nome_database
```

## Configurazione email SMTP

```dotenv
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=indirizzo_email
SMTP_PASSWORD=password_email
SMTP_FROM=indirizzo_email
SMTP_USE_SSL=false
SMTP_STARTTLS=true
```

`SMTP_PASSWORD` deve contenere la password configurata per l'invio SMTP. Alcuni provider, come Gmail, potrebbero richiedere una password applicativa o impostazioni aggiuntive sull'autenticazione.

È possibile usare SSL diretto impostando:

```dotenv
SMTP_USE_SSL=true
SMTP_PORT=465
SMTP_STARTTLS=false
```

oppure STARTTLS impostando:

```dotenv
SMTP_USE_SSL=false
SMTP_PORT=587
SMTP_STARTTLS=true
```

## Configurazione Flask

Generare una chiave segreta casuale e inserirla in `.env`:

```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```

```dotenv
FLASK_SECRET_KEY=chiave_generata
FLASK_DEBUG=false
```

## Avvio dell'applicazione

```bash
python web_form_server_2.py
```

L'applicazione sarà disponibile all'indirizzo:

```text
http://127.0.0.1:5000
```

## Route principali

| Percorso | Metodo | Accesso | Descrizione |
|---|---|---|---|
| `/login` | GET, POST | Pubblico | Accesso utente |
| `/registrazione` | GET, POST | Pubblico | Creazione account |
| `/rinvia-conferma` | GET, POST | Pubblico | Richiesta di una nuova email di conferma |
| `/conferma-email/<token>` | GET | Pubblico | Attivazione account tramite token |
| `/dashboard` | GET | Autenticato | Visualizzazione e filtro degli studenti |
| `/modulo` | GET | Autenticato | Form di inserimento persona |
| `/submit` | POST | Autenticato | Salvataggio temporaneo dei dati nel riepilogo |
| `/riepilogo` | GET | Autenticato | Visualizzazione dei dati inseriti |
| `/informativa` | GET | Pubblico | Informativa del sito |
| `/logout` | GET, POST | Autenticato | Uscita dall'applicazione |

## Sicurezza

- Mantenere `.env` fuori dal controllo di versione
- Non condividere chiavi segrete, password database o credenziali SMTP
- Usare password lunghe per gli account
- Usare HTTPS in ambiente di produzione
- Impostare `FLASK_DEBUG=false` in produzione
- Le query SQL utilizzano parametri invece della concatenazione diretta dei valori

## Note

Il link di conferma email ha una durata massima di 24 ore. Il progetto usa sessioni lato Flask: in produzione è consigliabile configurare un server o una sorgente di sessione adatta e una chiave segreta stabile.