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
cd tepsit-web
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

[![Database ERD](docs/erd.svg)](https://erddocs.com/#sql=v1.H4sIAAAAAAAACt1aWXPbuhV-5684zYuklJIpOem9scczYSQ44VQifUkqrftCwhJsoyUJDQkpzf31HYiLuGqzlDjNiyPgw1m-c3CwEN0uLJ4Xk-_q3KcBWH-MYbT0F1K3CysSRpQF8L436PVFwzPni-jq4uLbt2-9xfPC_47FmF5A-IXU7QrEFxbxK-gPfuspPSUeNAwJ5gyodwU6W8HggwwDZfA3wJ5HoP_h6vI3gfoa6yIwJx5EJFyR8Ar6Su9d73LQneCQ4tGnAu7uy90V_N5TepeKJFnIFpY7E2OE4Abe6IajTm3D-aqOp8gxdOdfyDTeXEuWrZo22KaqW-rQ1gz9ej2UU584fwqpN_Dmr4pypShvriVJunj7l3dKX-mDAH00xiNn-EU11aGNTMdCtjMca0i3bz5-rGuGtxfXOyWYyJqObasiImlvkmGMx6ow3xkauo7WnggRNc1VCbo6QRYs-ePv_sO7dXcSuxHm-AFH5ArckDzRiIcsmjEPR5zOmCtAAtU98l-qxeLhkvNliEWkPQwcP6z_ujMPRxGN9QxNpNoIbPXTGGU90JYAXG3kAg14u9_vgG7YoE_HY1l0rFHEhRUOZ884bA-UEgAHAXNyHmXIDxug1AGkf9Z0dKMFARt9ghG6VadjG0R4LGTfpLzFXKP0t_NEAhJiz5nR6_PSRH0fP9GARnw5JwGvJayC2UUdmztWjCUNkEQkccFjwdODxx6K_ZwumONTPxeA98qvxKuPOQkpqaMz7drBYsB-Ie8jjoN5lwawICF4BFY04gRcn8wpfqQB9kjsNRaEQPsrmVOIGOcsHoDXAzCQx0fCOV3hjtBQoq0qC9pSfbJJcpU-SXZn7KmuORNXbN4ywcUgYY4T2-PCnMyoj732ZV8edKTOj6Q3CSrBQbAUtryM4LK0E1G8D5eZyldA5oKElM3ZichMpf0QMjNlJFj67RYPqU8iHpKW3FqQgOPk14b31MqfSnwyB0_De0nYiWgXIiZpqdhIOKp6HBqks8emtHwtQvZIooiFtRuCXO_Ri1iyU6gyXUQQH1Nv099XlE623G12C8Qjjyxgxd1aBbbAUfSNhXPnGUfPOez79zVgLDKMucBp8H3t2sawDKy8wpW4MZBO8464Ctpjh3eXDmra4wnQMNlFlwG_FHFb9nI1qG3U1daQw6iVAF4_edtOE3udIrYmz2kqyxxz7AQ4mlEuyivmpNgfiQikBXrSklu3LbmlejxkraKkvcvUGerP60-FFatPg3X7jjKzYpxtVr538qBTPSV67EnMpThM0SyknDOxioZYLLstucXE3qYUMndBoibJGYX9nqKk8X35vJUb9iBlu_bbF9SkckJWJY_nRLDyp7jlcoGT__KaXPs1rzLEpjDeETYcNKWRadwlCafdAvqnZtlWLfg6S091_NkwNfvL5Gaqj9CtpqMRxH_NGzdkjLsfXY_NsPfMIu6uLzgtNJyamn2f4uCrhv5Rf2AF1QILjdHQBjdye-vUV63SlYkc98X1S_Su_5e0ZoUtHvaU9vmFEalCGdyV26sGWGDKjTKEbBnM29HSb69HxRn1NhaxnjEduICsO24RU0dNSc3Ow7emMYF2O5nl7sqFfzMa5Iu_G7nAglhScWLcZNR0OsmwbG11_eKobE7exAzEgz6bxvQOPt1ngvKMlniUs4F5Ept4O3cK1xzmtyVxGX62NK5cC5wvkX9ovmb-xAn78nw9MPV-apLlDtv7JFkKP3uSZYvgq0iyJHcSkwQm_XGKBNxcvryiDCw7fe6ErF7-bMvHEvps6Vi-RTrv2p2XNtms3qdY1s-awf-3a33tJBB5rAVzOqPpJWZ80CEQzXBIZ5gTaZPx9cj8p0l1bCOz9GFSAlBHI7gztYlq3sPf0T20187usKD-W15BQxXRpEtOekRLKWbt4u-dZuWvTwrWZB27jJjq2h9TFNsST4Z2_Hen7tI9ZkF9vu8QC5Kzfjv5zwE2OE2Rr4EcYlE2nMTDibMM6IrNcBqs3MFUzl-tVMOc3rm0C7ADXGyMdh3mSCeTMrjTy7RiVN3Makm7CNzlaPPUOmJKHcd1dqFSUB-3nmA2701VBZi__agEZOPW-iWNpg9NNBHPWvYoo3Uj6l96NJTTiTHSbu_rL5pK0reauevdxM5aewZD9qmuZ1C7f2E9q_LDKup5TTmw8p3BmP2q0xkUb69JxygcU5_yvTZZeeSLJ6goaENDt2xT1XS7inHow-N_nL4Lt4aJtM96UmOLJRRMdItMpA-RVfjcsS7FYOgwQmNkIxiq1lAdoVqfT5DtZV8qoC3O5Ct3wZ3Cp98Gh-T9lQ_qlKcrYUFx9mHy5SwesUVpcCVB_SQiC9prmcwW64LqzZfKI7ncfxeUt3yPObRH5HfZtnt7lLdJtL98TtfFaSP5-Mhsl3v5wny7lobGZKKJmlt40Vv_KLnpuXL1RXDDk-TG18o1EmofJDc9VV6P_x_R0wlSdy4AAA)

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