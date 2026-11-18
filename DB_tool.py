import os
import hmac
from datetime import date
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from werkzeug.security import check_password_hash, generate_password_hash


load_dotenv(Path(__file__).with_name(".env"))


def connetti_database():
    configurazione = {
        "host": os.getenv("DB_HOST"),
        "user": os.getenv("DB_USER"),
        "password": os.getenv("DB_PASSWORD"),
        "database": os.getenv("DB_NAME"),
    }
    mancanti = [chiave for chiave, valore in configurazione.items() if valore is None]
    if mancanti:
        raise RuntimeError("Configura nel file .env i parametri: " + ", ".join(mancanti))

    return mysql.connector.connect(**configurazione)


def esegui_select(cursor, query, parametri=None):
    cursor.execute(query, parametri or ())
    colonne = [colonna[0] for colonna in cursor.description]
    return [dict(zip(colonne, riga)) for riga in cursor.fetchall()]


def _query_studenti():
    return """
        SELECT
            CONCAT(nome, ' ', cognome) AS Nome,
            data_nascita AS Data_nascita,
            CASE sesso
                WHEN 'M' THEN 'Maschio'
                WHEN 'F' THEN 'Femmina'
                ELSE 'Altro'
            END AS Sesso
        FROM Studenti
    """


def visualizza_persone():
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        return esegui_select(
            cursor,
            _query_studenti() + " ORDER BY cognome, nome",
        )
    finally:
        cursor.close()
        conn.close()


def inserisci_persona(nome, data_nascita, sesso, cod_classe=None):
    parti_nome = (nome or "").strip().split(maxsplit=1)
    if len(parti_nome) != 2:
        print("Inserisci sia il nome sia il cognome")
        return

    nome, cognome = parti_nome
    sesso_db = {
        "maschio": "M",
        "m": "M",
        "femmina": "F",
        "f": "F",
        "altro": "Altro",
    }.get((sesso or "").strip().lower())
    if sesso_db is None:
        print("Errore: sesso non valido")
        return

    try:
        data_nascita = date.fromisoformat(data_nascita)
    except (TypeError, ValueError):
        print("Data non valida. Usa il formato AAAA-MM-GG")
        return

    if cod_classe is None:
        print("Errore: l'ID della classe è obbligatorio")
        return
    try:
        cod_classe = int(cod_classe)
    except (TypeError, ValueError):
        print("Errore: ID della classe non valido")
        return

    conn = connetti_database()
    cursor = conn.cursor()
    query = """
        INSERT INTO Studenti (nome, cognome, data_nascita, sesso, cod_Classe)
        VALUES (%s, %s, %s, %s, %s)
    """
    try:
        cursor.execute(query, (nome, cognome, data_nascita, sesso_db, cod_classe))
        conn.commit()
        print("Studente inserito correttamente")
    except mysql.connector.Error as errore:
        conn.rollback()
        print("Errore durante l'inserimento:", errore)
    finally:
        cursor.close()
        conn.close()


def cerca_persone(nome=None, sesso=None, data_da=None, data_a=None):
    parametri = []
    condizioni = []

    if nome is not None:
        condizioni.append("LOWER(CONCAT(nome, ' ', cognome)) LIKE LOWER(%s)")
        parametri.append(f"%{nome}%")

    if sesso is not None:
        sesso_db = {
            "maschio": "M",
            "m": "M",
            "femmina": "F",
            "f": "F",
            "altro": "Altro",
        }.get(sesso.strip().lower())
        if sesso_db is None:
            print("Sesso non valido")
            return []
        condizioni.append("sesso = %s")
        parametri.append(sesso_db)

    if data_da is not None:
        try:
            data_da = date.fromisoformat(data_da)
        except (TypeError, ValueError):
            print("Data iniziale non valida. Usa AAAA-MM-GG")
            return []
        condizioni.append("data_nascita >= %s")
        parametri.append(data_da)

    if data_a is not None:
        try:
            data_a = date.fromisoformat(data_a)
        except (TypeError, ValueError):
            print("Data finale non valida. Usa AAAA-MM-GG")
            return []
        condizioni.append("data_nascita <= %s")
        parametri.append(data_a)

    if data_da is not None and data_a is not None and data_da > data_a:
        print("Errore: la data iniziale è successiva alla data finale")
        return []

    query = _query_studenti()
    if condizioni:
        query += " WHERE " + " AND ".join(condizioni)
    query += " ORDER BY cognome, nome"

    conn = connetti_database()
    cursor = conn.cursor()
    try:
        return esegui_select(cursor, query, tuple(parametri))
    except mysql.connector.Error as errore:
        print("Errore durante la ricerca:", errore)
        return []
    finally:
        cursor.close()
        conn.close()


def crea_utente(nome, cognome, email, password, ruolo="base"):
    if ruolo not in {"gestore", "base"} or not password:
        return False

    password_hash = generate_password_hash(password, method="scrypt")
    conn = connetti_database()
    cursor = conn.cursor()
    query = """
        INSERT INTO Utenti (nome, cognome, email, password_hash, ruolo)
        VALUES (%s, %s, %s, %s, %s)
    """
    try:
        cursor.execute(query, (nome, cognome, email, password_hash, ruolo))
        conn.commit()
        return True
    except mysql.connector.Error:
        conn.rollback()
        return False
    finally:
        cursor.close()
        conn.close()


def utente_in_attesa(email):
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT nome, cognome FROM Utenti WHERE email = %s AND attivo = 0",
            (email,),
        )
        utente = cursor.fetchone()
        if not utente:
            return None
        return {"nome": utente[0], "cognome": utente[1]}
    finally:
        cursor.close()
        conn.close()


def attiva_utente(email):
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE Utenti SET attivo = 1 WHERE email = %s AND attivo = 0",
            (email,),
        )
        conn.commit()
        return cursor.rowcount == 1
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def autentica_utente(email, password):
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT ID, nome, cognome, email, password_hash, ruolo, attivo "
            "FROM Utenti WHERE email = %s",
            (email,),
        )
        utente = cursor.fetchone()

        if not utente or not utente[6]:
            return None

        password_archiviata = utente[4]
        metodi_hash = ("scrypt:", "pbkdf2:", "argon2:")

        if password_archiviata.startswith(metodi_hash):
            password_corretta = check_password_hash(password_archiviata, password)
        else:
            # Migrazione retroattiva: converte una vecchia password in chiaro.
            password_corretta = hmac.compare_digest(password_archiviata, password)
            if password_corretta:
                nuovo_hash = generate_password_hash(password, method="scrypt")
                cursor.execute(
                    "UPDATE Utenti SET password_hash = %s WHERE ID = %s",
                    (nuovo_hash, utente[0]),
                )
                conn.commit()

        if not password_corretta:
            return None

        return {
            "ID": utente[0],
            "nome": utente[1],
            "cognome": utente[2],
            "email": utente[3],
            "ruolo": utente[5],
        }
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()