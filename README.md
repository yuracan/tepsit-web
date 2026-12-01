# tepsit-web

Applicazione web sviluppata con Flask e MySQL per la gestione scolastica di studenti, professori, classi, materie e voti.

## Funzionalità

- Registrazione di studenti e professori con conferma dell'indirizzo email
- Login, logout e reimpostazione della password tramite link temporaneo
- Invio di email tramite SMTP con supporto SSL diretto o STARTTLS
- Hash delle password con scrypt tramite Werkzeug
- Migrazione automatica delle vecchie password in chiaro verso l'hash scrypt
- Ruoli: `base` per gli studenti, `gestore` per i professori e `admin` per gli amministratori
- Selezione della classe per i professori e assegnazione a classi e materie da parte dell'amministratore
- Dashboard con studenti, voti e filtri per persona, materia, tipologia, periodo, anno e data
- Inserimento, modifica ed eliminazione dei dati degli studenti da parte dei professori autorizzati
- Inserimento e modifica dei voti da parte dei professori gestori
- Inviti email per completare la registrazione a una classe
- Gestione degli utenti e delle assegnazioni amministrative
- Calcolo delle medie dei voti per materia e della media totale per gli studenti
- Prevenzione delle SQL injection mediante query parametrizzate

## Tecnologie utilizzate

- Python 3.10 o superiore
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
├── DB_tool.py                 Funzioni per database e autenticazione
├── web_form_server_2.py       Applicazione Flask e definizione delle route
├── registroscolastico.sql     Schema SQL iniziale del database
├── .env.example               Modello della configurazione ambiente
├── requirements.txt           Dipendenze Python
├── docs/                      Documentazione, diagramma ERD e immagini
├── static/                    Fogli di stile CSS
├── templates/                 Template HTML
└── README.md
```

## Requisiti

- Python 3.10 o superiore
- MySQL
- Un account email con accesso SMTP

## Installazione

1. Entrare nella cartella del progetto:

```bash
cd tepsit-web
```

2. Su Windows creare e attivare un ambiente virtuale:

```bash
python -m venv .venv
.venv\Scripts\activate
```

Su Linux o macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

3. Installare le dipendenze:

```bash
pip install -r requirements.txt
```

4. Importare lo schema MySQL:

```bash
mysql -u <utente> -p <nome_database> < registroscolastico.sql
```

In alternativa è possibile importare `registroscolastico.sql` da phpMyAdmin o da un altro client MySQL.

5. Creare il file `.env` a partire dall'esempio:

```bash
copy .env.example .env
```

Su Linux o macOS:

```bash
cp .env.example .env
```

## Configurazione database

Le credenziali MySQL vengono lette dalle seguenti variabili:

```dotenv
DB_HOST=indirizzo_database
DB_USER=utente_mysql
DB_PASSWORD=password_mysql
DB_NAME=nome_database
```

Lo schema include le tabelle principali `utenti`, `studenti`, `professori`, `classi`, `materie`, `professori_classi`, `professori_materie` e `voti`.

[![Database ERD](docs/erd.svg)](https://erddocs.com/#sql=v1.H4sIAAAAAAAACuVZX3OjNhB_51Ns82LnajvYl7RXZzJzHCh3TDHkAN_M9QUrtpJoCsgDstO7T98RxjYYMNg5T5s2Lw7ST_tfuyup24X503z0TZkFNATnswHaIphL3S4sSRRTFsJVb9Dri4Enzufx8OLi-fm5N3-aB9-wWNMLCb-Qul2B-MRiPoT-4Nee3JNXi9SIYM6A-kPQ6BTkfgcG8uAXwL5PYDAYXiaoLyteBGbEh5hESxINoS_3LntvB90RjijWPuRwd5_uhvCuJ_feypLkIFdI7o0sDcENnJmWp4xdy_uiGGPkWab3B7Kts2vJcRXbBddWTEdRXd0yr5OlnAbE-y6o3sDZz7I8lOWza0mSLt78dCn35T4I0HvL0Dz1k2Irqotsz0Gupxo6Mt2b9-_LhuHNxXUtBRs5Y8N1CiTS8SoalmEoQnxPtUwTJZoIEiXDRQqmMkIOLPjDu-D-MplOfadhju9xTIYwicgjjXnE4inzcczplE0ESKC6R_6tuTg8WnC-iLDwtI-B4_vkdzL1cRzTFR_VRoqLwFU-GGgzA20JYKJrE6Ahb_f752BaLphjw-iIiQRFJrDE0fQJR-2BvAPAYci8jEYb5G9boHQOyPyom-hGD0OmfQAN3SpjwwXhHge5N2u7rWyN1t_eIwlJhH1vSq9PayYaBPiRhjTmixkJeanBCpg607GZ56ywpAKSkiQT8Fn4eO-z-_w8p3PmBTTIOOBKfk12DTAnESVl5lxP1VgxZK9X-3nEHkgcs6g0njKzR9sgDbTHGgQJMPW3831ZPt9YaxtsxCcPLGT5zV6AzXEcP7No5j3h-CmDvboqAWPO6ZJNgNPwW6LaVrANWH5NjvSqE2oR1CBB3K0XVaUIAVLTJLwLeFWG25MKSlD7TJfYZJQA8ZGmlQD-_cbbV4yaFqEXp44Z5tgLcTylHE9ghjnJz8fCxBMg4SJot0atTuu21WkpPo9Y64BIbp6l_o_pZ8GrwiCdqQmCMsPmAAcZNVowf-PxNA5Jq9Pa7GLxkZxhdiNA17yIPpCIBiTkbCvsf9VvS1butWS8xmdLJiw0I1MaYL992RmcF1tDnz2KDJh6YhpRzlniCCxa8VanxSLsk10vzElcRXljwn5PlgV4vW9flm1TthFls03gcBEFMU-CZU5CjtOvsvST2qKQe2ZEKP1dnFwnwMlfvCSSGhxP0opS3av_qEgTwaKHMzqlMCcR-CQNFQLxFEd0ijmRtmFVjsye6BTDRfbOeU4CUDQN7mx9pNhf4Xf0Fdoiys5rJCg_AuU4FBFVvDrpjBjZsW07_10rVrZtyEmzmagTYmzqn8doJcuq2LVXv7W8d_r3HPvs3CESpLm4nf5zgAxeledLIIdItM3bq-XEW4R0yaZ47azM1u5kq3jRzevy3s7BDlCx0ttlmCOVXK3HtVquc15RzU02bOeBdYpWb60jttRxts60EjkB1uMvCeUyTEKXeEnPkC_-7bSR6Oy2BbU6bMpqToPV6A_ISI3dXQBma2AhqLZqJZeouqnaaCRuNBuUgrIV5Zd8FSVhZGn67dfydmOH-l4x667MauvFCQRpUiFOwLZ5cTgp88OqwmlFOTB7n0CYZhn2BIzr8-oJmO5PhMcwNGhAeaPuNIt8cVYQWVS1TMe1Fd10ixiP3j_86fUncGvZSP9opok9n7fBRrfIRqaKnNz9SJL_wTJBQwZyEaiKoyoaKtX5B2yxXV0KoD3KZMtFTp3cXXGFQp3mzAdlzNctRI7x5ibz5VY8orerUCVF_UOGzHEvteSmQ8ix3l5tHmnL5u1jVvIGe6iB5-tkq-_JsjKJ8Zfv6TI_bSkf75n9dN--MN6uJdUajXSRc3MvyOWP4FXP48UX6Ion8MrX8RIKpQ_gVU_jyfq_AZAeJGvnIAAA)

## Configurazione email SMTP

```dotenv
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=indirizzo_email
SMTP_PASSWORD=password_email
SMTP_FROM=indirizzo_email
SMTP_USE_SSL=false
SMTP_STARTTLS=true
SMTP_TIMEOUT=15
```

`SMTP_PASSWORD` deve contenere la password configurata per l'invio SMTP. Alcuni provider richiedono una password applicativa o impostazioni specifiche sull'autenticazione.

Per SSL diretto:

```dotenv
SMTP_USE_SSL=true
SMTP_PORT=465
SMTP_STARTTLS=false
```

Per STARTTLS:

```dotenv
SMTP_USE_SSL=false
SMTP_PORT=587
SMTP_STARTTLS=true
```

## Configurazione Flask

Generare una chiave segreta casuale:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

```dotenv
FLASK_SECRET_KEY=chiave_generata
CODICE_GESTORE=codice_segreto_professori
```

`CODICE_GESTORE` permette la registrazione degli account professore/gestore. Può essere definito anche come `CODICE_PROFESSORE`.

## Avvio dell'applicazione

```bash
python web_form_server_2.py
```

L'applicazione sarà disponibile all'indirizzo:

```text
http://127.0.0.1:5000
```

Nell'avvio standard di questo progetto il server Flask è configurato in modalità debug; non deve essere esposto direttamente a Internet in produzione.

## Route principali

| Percorso | Metodo | Accesso | Descrizione |
|---|---|---|---|
| `/` | GET | Pubblico | Reindirizza al login |
| `/login` | GET, POST | Pubblico | Accesso utente |
| `/registrazione` | GET, POST | Pubblico | Registrazione studente o professore |
| `/rinvia-conferma` | GET, POST | Pubblico | Richiede un nuovo link di conferma email |
| `/conferma-email/<token>` | GET | Pubblico | Attiva un account |
| `/password-dimenticata` | GET, POST | Pubblico | Richiede il reset della password |
| `/reimposta-password/<token>` | GET, POST | Pubblico | Imposta una nuova password |
| `/dashboard` | GET | Autenticato | Visualizza studenti e voti filtrabili |
| `/seleziona-classe` | GET, POST | Professore | Seleziona la classe di lavoro |
| `/modulo` | GET | Professore | Mostra il modulo per invitare uno studente |
| `/submit` | POST | Professore | Invia i dati per la registrazione di uno studente |
| `/completa-registrazione/<token>` | GET, POST | Pubblico | Completa la registrazione ricevuta tramite invito |
| `/studenti/<persona_id>/modifica` | POST | Profili autorizzati | Modifica uno studente |
| `/studenti/<persona_id>/elimina` | POST | Profili autorizzati | Elimina uno studente |
| `/utenti` | GET | Professore o amministratore | Visualizza gli utenti |
| `/utenti/<utente_id>/modifica` | POST | Professore o amministratore | Modifica un utente |
| `/utenti/<utente_id>/elimina` | POST | Profili autorizzati | Elimina un utente |
| `/voti/aggiungi` | GET, POST | Professore | Aggiunge un voto |
| `/voti/<voto_id>/modifica` | GET, POST | Amministratore | Modifica un voto |
| `/amministrazione` | GET, POST | Amministratore | Gestisce assegnazioni di classi e materie |
| `/informativa` | GET | Pubblico | Visualizza l'informativa |
| `/logout` | GET, POST | Autenticato | Chiude la sessione |

## Sicurezza

- Mantenere `.env` fuori dal controllo di versione
- Non condividere chiavi segrete, password del database o credenziali SMTP
- Usare password lunghe per gli account
- Usare HTTPS e un server WSGI in ambiente di produzione
- Disattivare il debug prima dell'esposizione pubblica dell'applicazione
- Le query SQL utilizzano parametri invece della concatenazione diretta dei valori
- I link di conferma scadono dopo 24 ore, quelli di reset password dopo un'ora e gli inviti dopo una settimana

## Note

Le sessioni sono gestite da Flask mediante cookie firmato. In produzione utilizzare una chiave segreta stabile e configurazioni appropriate per il deployment.