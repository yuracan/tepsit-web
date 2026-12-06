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
            ID,
            CONCAT(nome, ' ', cognome) AS Nome,
            nome,
            cognome,
            data_nascita AS Data_nascita,
            sesso,
            cod_Classe,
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
        return False, "Inserisci sia il nome sia il cognome"

    nome, cognome = parti_nome
    sesso_db = {
        "maschio": "M",
        "m": "M",
        "femmina": "F",
        "f": "F",
        "altro": "Altro",
    }.get((sesso or "").strip().lower())
    if sesso_db is None:
        return False, "Sesso non valido"

    try:
        data_nascita = date.fromisoformat(data_nascita)
    except (TypeError, ValueError):
        return False, "Data non valida. Usa il formato AAAA-MM-GG"

    if cod_classe is None:
        return False, "L'ID della classe è obbligatorio"
    try:
        cod_classe = int(cod_classe)
    except (TypeError, ValueError):
        return False, "ID della classe non valido"

    conn = connetti_database()
    cursor = conn.cursor()
    query = """
        INSERT INTO Studenti (nome, cognome, data_nascita, sesso, cod_Classe)
        VALUES (%s, %s, %s, %s, %s)
    """
    try:
        cursor.execute(query, (nome, cognome, data_nascita, sesso_db, cod_classe))
        conn.commit()
        return True, "Studente inserito correttamente"
    except mysql.connector.Error:
        conn.rollback()
        raise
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


def crea_utente(nome, cognome, email, password, ruolo="base", data_nascita=None, sesso=None, cod_classe=None):
    if ruolo not in {"gestore", "base"} or not password:
        return False

    password_hash = generate_password_hash(password, method="scrypt")
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT ID FROM utenti WHERE email=%s", (email.lower(),))
        if cursor.fetchone():
            return False

        if ruolo == "base":
            if not data_nascita or not sesso:
                return False
            sesso_db = {"maschio": "M", "femmina": "F", "altro": "Altro"}.get(sesso.lower(), sesso)
            cursor.execute(
                "INSERT INTO Studenti (nome, cognome, data_nascita, sesso, cod_Classe, attivo) "
                "VALUES (%s, %s, %s, %s, %s, 0)",
                (nome, cognome, data_nascita, sesso_db, cod_classe),
            )
            riferimento_id = cursor.lastrowid
            ruolo_account = "studente"
        else:
            cursor.execute(
                "INSERT INTO Professori (nome, cognome, attivo) VALUES (%s, %s, 0)",
                (nome, cognome),
            )
            riferimento_id = cursor.lastrowid
            ruolo_account = "professore"

        cursor.execute(
            "INSERT INTO utenti (email, password_hash, ruolo, ID_riferimento, attivo) "
            "VALUES (%s, %s, %s, %s, 0)",
            (email.lower(), password_hash, ruolo_account, riferimento_id),
        )
        conn.commit()
        return True
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def utente_in_attesa(email):
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT ruolo, ID_riferimento FROM utenti WHERE email=%s AND attivo=0",
            (email.lower(),),
        )
        account = cursor.fetchone()
        if not account:
            return None

        ruolo, riferimento = account
        if ruolo == "studente" and riferimento:
            cursor.execute("SELECT nome, cognome FROM Studenti WHERE ID=%s", (riferimento,))
            profilo = cursor.fetchone()
            if profilo:
                return {"nome": profilo[0], "cognome": profilo[1]}
        elif ruolo == "professore" and riferimento:
            cursor.execute("SELECT nome, cognome FROM Professori WHERE ID=%s", (riferimento,))
            profilo = cursor.fetchone()
            if profilo:
                return {"nome": profilo[0], "cognome": profilo[1]}
        return {"nome": "Utente", "cognome": ""}
    finally:
        cursor.close()
        conn.close()


def attiva_utente(email):
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT ruolo, ID_riferimento FROM utenti WHERE email=%s AND attivo=0",
            (email.lower(),),
        )
        account = cursor.fetchone()
        if not account:
            return False

        ruolo, riferimento = account
        cursor.execute("UPDATE utenti SET attivo=1 WHERE email=%s AND attivo=0", (email.lower(),))
        if riferimento and ruolo in {"studente", "professore"}:
            tabella = "Studenti" if ruolo == "studente" else "Professori"
            cursor.execute(f"UPDATE {tabella} SET attivo=1 WHERE ID=%s", (riferimento,))
        conn.commit()
        return True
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
            "SELECT ID, password_hash, ruolo, ID_riferimento, attivo "
            "FROM utenti WHERE email=%s",
            (email.lower(),),
        )
        account = cursor.fetchone()
        if not account or not account[4]:
            return None

        account_id, password_archiviata, ruolo_account, riferimento, _ = account
        if not password_archiviata:
            return None
        if password_archiviata.startswith(("scrypt:", "pbkdf2:", "argon2:")):
            password_corretta = check_password_hash(password_archiviata, password)
        else:
            password_corretta = hmac.compare_digest(password_archiviata, password)
        if not password_corretta:
            return None

        nome = ""
        cognome = ""
        if ruolo_account == "studente" and riferimento:
            cursor.execute("SELECT nome, cognome FROM Studenti WHERE ID=%s", (riferimento,))
            profilo = cursor.fetchone()
            if profilo:
                nome, cognome = profilo
        elif ruolo_account == "professore" and riferimento:
            cursor.execute("SELECT nome, cognome FROM Professori WHERE ID=%s", (riferimento,))
            profilo = cursor.fetchone()
            if profilo:
                nome, cognome = profilo

        ruolo_app = {"studente": "base", "professore": "gestore", "admin": "admin"}.get(ruolo_account)
        if not ruolo_app:
            return None

        return {
            "ID": riferimento if riferimento is not None else account_id,
            "account_id": account_id,
            "riferimento_id": riferimento,
            "nome": nome,
            "cognome": cognome,
            "email": email.lower(),
            "ruolo": ruolo_app,
        }
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def modifica_persona(persona_id, nome, data_nascita, sesso, cod_classe=None):
    parti_nome = (nome or "").strip().split(maxsplit=1)
    if len(parti_nome) != 2:
        return False, "Inserisci sia il nome sia il cognome"

    nome, cognome = parti_nome
    sesso_db = {
        "maschio": "M", "m": "M",
        "femmina": "F", "f": "F",
        "altro": "Altro",
    }.get((sesso or "").strip().lower())
    if sesso_db is None:
        return False, "Sesso non valido"

    try:
        data_nascita = date.fromisoformat(data_nascita)
        persona_id = int(persona_id)
        cod_classe = int(cod_classe)
    except (TypeError, ValueError):
        return False, "Dati dello studente non validi"

    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE Studenti SET nome=%s, cognome=%s, data_nascita=%s, sesso=%s, cod_Classe=%s WHERE ID=%s",
            (nome, cognome, data_nascita, sesso_db, cod_classe, persona_id),
        )
        conn.commit()
        return cursor.rowcount == 1, "Studente aggiornato correttamente" if cursor.rowcount == 1 else "Studente non trovato"
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def elimina_persona(persona_id):
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM Studenti WHERE ID=%s", (int(persona_id),))
        conn.commit()
        return cursor.rowcount == 1
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def visualizza_utenti():
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT u.ID, u.email, u.ruolo, u.attivo, u.ID_riferimento "
            "FROM utenti u ORDER BY u.email"
        )
        elenco = []
        for r in cursor.fetchall():
            nome, cognome = "", ""
            account_id, email, ruolo, attivo, riferimento = r
            if ruolo == "studente" and riferimento:
                cursor.execute("SELECT nome, cognome FROM Studenti WHERE ID=%s", (riferimento,))
                profilo = cursor.fetchone()
                if profilo:
                    nome, cognome = profilo
            elif ruolo == "professore" and riferimento:
                cursor.execute("SELECT nome, cognome FROM Professori WHERE ID=%s", (riferimento,))
                profilo = cursor.fetchone()
                if profilo:
                    nome, cognome = profilo
            elenco.append({"ID": account_id, "nome": nome, "cognome": cognome,
                           "email": email, "ruolo": ruolo, "attivo": attivo,
                           "ID_riferimento": riferimento})
        return elenco
    finally:
        cursor.close()
        conn.close()


def visualizza_utenti_base():
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT u.ID, s.nome, s.cognome, u.email, u.attivo, u.ID_riferimento "
            "FROM utenti u JOIN Studenti s ON s.ID=u.ID_riferimento "
            "WHERE u.ruolo='studente' ORDER BY s.cognome, s.nome"
        )
        return [{"ID": r[0], "nome": r[1], "cognome": r[2], "email": r[3],
                 "ruolo": "base", "attivo": r[4], "ID_riferimento": r[5]}
                for r in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()


def modifica_utente(utente_id, nome, cognome, email, ruolo, attivo=True, password=None):
    account_id = int(utente_id)
    ruolo_account = "studente" if ruolo.strip().lower() == "base" else "professore"
    attivo_db = 1 if attivo else 0

    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT ID_riferimento FROM utenti WHERE ID=%s AND ruolo=%s",
                       (account_id, ruolo_account))
        account = cursor.fetchone()
        if not account:
            return False
        riferimento = account[0]

        tabella = "Studenti" if ruolo_account == "studente" else "Professori"
        cursor.execute(f"UPDATE {tabella} SET nome=%s, cognome=%s, attivo=%s WHERE ID=%s",
                       (nome.strip(), cognome.strip(), attivo_db, riferimento))

        if password:
            password_hash = generate_password_hash(password, method="scrypt")
            cursor.execute(
                "UPDATE utenti SET email=%s, password_hash=%s, attivo=%s WHERE ID=%s",
                (email.strip().lower(), password_hash, attivo_db, account_id),
            )
        else:
            cursor.execute(
                "UPDATE utenti SET email=%s, attivo=%s WHERE ID=%s",
                (email.strip().lower(), attivo_db, account_id),
            )
        conn.commit()
        return True
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def elimina_utente(utente_id):
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT ruolo, ID_riferimento FROM utenti WHERE ID=%s", (int(utente_id),))
        account = cursor.fetchone()
        if not account:
            return False
        ruolo, riferimento = account
        cursor.execute("DELETE FROM utenti WHERE ID=%s", (int(utente_id),))
        if riferimento and ruolo in {"studente", "professore"}:
            tabella = "Studenti" if ruolo == "studente" else "Professori"
            cursor.execute(f"DELETE FROM {tabella} WHERE ID=%s", (riferimento,))
        conn.commit()
        return True
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def visualizza_materie_professore(professore_id):
    professore_id = risolvi_professore_id(professore_id)
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT DISTINCT m.ID, m.nome FROM materie m "
            "JOIN professori_materie pm ON pm.cod_Materia=m.ID "
            "WHERE pm.cod_Professore=%s ORDER BY m.nome",
            (int(professore_id),),
        )
        return [{"ID": riga[0], "nome": riga[1]} for riga in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()


def visualizza_studenti_professore(professore_id, anno_scolastico):
    professore_id = risolvi_professore_id(professore_id)
    anno_scolastico = str(anno_scolastico).replace("-", "/")
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT s.ID, s.nome, s.cognome, c.classe "
            "FROM Studenti s JOIN classi c ON c.ID=s.cod_Classe "
            "JOIN professori_classi pc ON pc.cod_Classe=c.ID "
            "WHERE pc.cod_Professore=%s "
            "AND REPLACE(c.anno_scolastico, '-', '/')=%s "
            "ORDER BY c.classe, s.cognome, s.nome",
            (int(professore_id), anno_scolastico),
        )
        return [{"ID": riga[0], "nome": riga[1], "cognome": riga[2], "classe": riga[3]}
                for riga in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()


def inserisci_voto(professore_id, studente_id, materia_id, voto, tipologia,
                   peso, periodo, data_voto, descrizione, anno_voto):
    anno_voto = str(anno_voto).replace("-", "/")
    if tipologia not in {"scritto", "pratico", "orale"}:
        return False, "Tipologia non valida"
    if periodo not in {"trimestre", "pentamestre"}:
        return False, "Periodo non valido"

    try:
        voto = float(voto)
        peso = float(peso)
        data_voto = date.fromisoformat(data_voto)
        if data_voto > date.today():
            return False, "La data del voto non può essere futura"
        if voto < 0 or voto > 10 or peso <= 0:
            return False, "Voto o peso non valido"
        studente_id = int(studente_id)
        materia_id = int(materia_id)
        professore_id = int(professore_id)

        anno_inizio = int(anno_voto.split("/", 1)[0])
        if data_voto < date(anno_inizio, 9, 1) or data_voto > date(anno_inizio + 1, 8, 31):
            return False, "La data deve appartenere all'anno scolastico corrente"
    except (TypeError, ValueError):
        return False, "Dati del voto non validi"

    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT 1 FROM Studenti s JOIN classi c ON c.ID=s.cod_Classe "
            "JOIN professori_classi pc ON pc.cod_Classe=c.ID "
            "WHERE s.ID=%s AND pc.cod_Professore=%s "
            "AND REPLACE(c.anno_scolastico, '-', '/')=%s",
            (studente_id, professore_id, anno_voto),
        )
        if not cursor.fetchone():
            return False, "Lo studente non appartiene alle tue classi nell'anno corrente"

        cursor.execute(
            "SELECT 1 FROM professori_materie WHERE cod_Professore=%s AND cod_Materia=%s",
            (professore_id, materia_id),
        )
        if not cursor.fetchone():
            return False, "Materia non assegnata al professore"

        cursor.execute(
            "INSERT INTO voti (voto, tipologia, peso, cod_Studente, cod_Materia, "
            "cod_Professore, periodo, data_voto, descrizione, anno_scolastico) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
            (voto, tipologia, peso, studente_id, materia_id, professore_id,
             periodo, data_voto, (descrizione or "").strip() or None, anno_voto),
        )
        conn.commit()
        return True, "Voto aggiunto correttamente"
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def visualizza_voti(studente=None, materia=None, tipologia=None, periodo=None,
                    anno_scolastico=None, data_da=None, data_a=None,
                    nome_utente=None, cognome_utente=None, professore_id=None,
                    classe_id=None):
    condizioni = []
    parametri = []

    if studente:
        condizioni.append("LOWER(CONCAT(s.nome, ' ', s.cognome)) LIKE LOWER(%s)")
        parametri.append(f"%{studente}%")
    if materia:
        condizioni.append("LOWER(m.nome) LIKE LOWER(%s)")
        parametri.append(f"%{materia}%")
    if tipologia:
        condizioni.append("v.tipologia = %s")
        parametri.append(tipologia)
    if periodo:
        condizioni.append("v.periodo = %s")
        parametri.append(periodo)
    if anno_scolastico:
        condizioni.append("REPLACE(v.anno_scolastico, '-', '/') = %s")
        parametri.append(str(anno_scolastico).replace("-", "/"))
    if data_da:
        try:
            data_da = date.fromisoformat(data_da)
        except (TypeError, ValueError):
            data_da = None
        if data_da:
            condizioni.append("v.data_voto >= %s")
            parametri.append(data_da)
    if data_a:
        try:
            data_a = date.fromisoformat(data_a)
        except (TypeError, ValueError):
            data_a = None
        if data_a:
            condizioni.append("v.data_voto <= %s")
            parametri.append(data_a)
    if nome_utente and cognome_utente:
        condizioni.append("s.nome = %s")
        parametri.append(nome_utente)
        condizioni.append("s.cognome = %s")
        parametri.append(cognome_utente)
    if professore_id:
        condizioni.append("EXISTS (SELECT 1 FROM professori_materie pm WHERE pm.cod_Professore = %s AND pm.cod_Materia = v.cod_Materia)")
        parametri.append(professore_id)
        condizioni.append("EXISTS (SELECT 1 FROM professori_classi pc WHERE pc.cod_Professore = %s AND pc.cod_Classe = s.cod_Classe)")
        parametri.append(professore_id)
        condizioni.append("v.cod_Professore = %s")
        parametri.append(professore_id)
    if classe_id:
        condizioni.append("s.cod_Classe = %s")
        parametri.append(classe_id)

    conn = connetti_database()
    cursor = conn.cursor()
    try:
        query = """
            SELECT
                v.ID,
                CONCAT(s.nome, ' ', s.cognome) AS studente,
                m.nome AS materia,
                v.voto,
                v.tipologia,
                v.peso,
                v.periodo,
                v.data_voto,
                v.descrizione,
                v.anno_scolastico
            FROM voti v
            JOIN studenti s ON s.ID = v.cod_Studente
            JOIN materie m ON m.ID = v.cod_Materia
        """
        if condizioni:
            query += " WHERE " + " AND ".join(condizioni)
        query += " ORDER BY v.anno_scolastico DESC, v.data_voto DESC, s.cognome, s.nome"
        return esegui_select(cursor, query, tuple(parametri))
    finally:
        cursor.close()
        conn.close()


def completa_registrazione(nome, cognome, email, password, data_nascita, sesso, cod_classe):
    if not nome or not cognome or not email or not password or not data_nascita or not sesso or not cod_classe:
        return False

    password_hash = generate_password_hash(password, method="scrypt")
    sesso_db = {"maschio": "M", "femmina": "F", "altro": "Altro"}.get(str(sesso).lower(), sesso)
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT ruolo, ID_riferimento, attivo FROM utenti WHERE email=%s", (email.lower(),))
        account = cursor.fetchone()
        if account:
            _, riferimento, attivo = account
            if attivo:
                return False
            cursor.execute(
                "UPDATE Studenti SET nome=%s, cognome=%s, data_nascita=%s, sesso=%s, cod_Classe=%s, attivo=1 WHERE ID=%s",
                (nome, cognome, data_nascita, sesso_db, cod_classe, riferimento),
            )
            cursor.execute(
                "UPDATE utenti SET password_hash=%s, attivo=1 WHERE email=%s",
                (password_hash, email.lower()),
            )
        else:
            cursor.execute(
                "INSERT INTO Studenti (nome, cognome, data_nascita, sesso, cod_Classe, attivo) "
                "VALUES (%s, %s, %s, %s, %s, 1)",
                (nome, cognome, data_nascita, sesso_db, cod_classe),
            )
            riferimento = cursor.lastrowid
            cursor.execute(
                "INSERT INTO utenti (email, password_hash, ruolo, ID_riferimento, attivo) "
                "VALUES (%s, %s, 'studente', %s, 1)",
                (email.lower(), password_hash, riferimento),
            )
        conn.commit()
        return True
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def visualizza_classi(anno_scolastico=None):
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        if anno_scolastico:
            anno_norm = str(anno_scolastico).replace("-", "/")
            cursor.execute(
                "SELECT ID, classe, anno_scolastico FROM classi "
                "WHERE REPLACE(anno_scolastico, '-', '/')=%s ORDER BY classe",
                (anno_norm,),
            )
        else:
            cursor.execute(
                "SELECT ID, classe, anno_scolastico FROM classi "
                "ORDER BY anno_scolastico DESC, classe"
            )

        righe = cursor.fetchall()
        if anno_scolastico and not righe:
            cursor.execute(
                "SELECT ID, classe, anno_scolastico FROM classi "
                "ORDER BY anno_scolastico DESC, classe"
            )
            righe = cursor.fetchall()

        return [
            {"ID": riga[0], "classe": riga[1], "anno_scolastico": riga[2]}
            for riga in righe
        ]
    finally:
        cursor.close()
        conn.close()


def risolvi_classe(nome_classe, anno_scolastico):
    nome_classe = (nome_classe or "").strip()
    anno_scolastico = (anno_scolastico or "").strip()
    if not nome_classe or not anno_scolastico:
        return None

    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT ID, classe, anno_scolastico FROM classi "
            "WHERE LOWER(classe)=LOWER(%s) AND anno_scolastico=%s",
            (nome_classe, anno_scolastico),
        )
        riga = cursor.fetchone()
        if not riga:
            return None
        return {"ID": riga[0], "classe": riga[1], "anno_scolastico": riga[2]}
    finally:
        cursor.close()
        conn.close()


def visualizza_classi_professore(professore_id, anno_scolastico):
    professore_id = risolvi_professore_id(professore_id)
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT c.ID, c.classe "
            "FROM classi c "
            "JOIN professori_classi pc ON pc.cod_Classe=c.ID "
            "WHERE pc.cod_Professore=%s "
            "AND REPLACE(c.anno_scolastico, '-', '/')=%s "
            "ORDER BY c.classe",
            (int(professore_id), str(anno_scolastico).replace("-", "/")),
        )
        return [{"ID": riga[0], "classe": riga[1]} for riga in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()


def trova_utente_attivo(email):
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT ruolo, ID_riferimento FROM utenti WHERE email=%s AND attivo=1",
            (email.lower(),),
        )
        account = cursor.fetchone()
        if not account:
            return None

        ruolo, riferimento = account
        if ruolo == "studente" and riferimento:
            cursor.execute("SELECT nome, cognome FROM Studenti WHERE ID=%s", (riferimento,))
            profilo = cursor.fetchone()
            if profilo:
                return {"nome": profilo[0], "cognome": profilo[1], "ruolo": "base"}
        elif ruolo == "professore" and riferimento:
            cursor.execute("SELECT nome, cognome FROM Professori WHERE ID=%s", (riferimento,))
            profilo = cursor.fetchone()
            if profilo:
                return {"nome": profilo[0], "cognome": profilo[1], "ruolo": "gestore"}
        elif ruolo == "admin":
            return {"nome": "Admin", "cognome": "", "ruolo": "admin"}
        return None
    finally:
        cursor.close()
        conn.close()


def reimposta_password(email, nuova_password):
    password_hash = generate_password_hash(nuova_password, method="scrypt")
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE utenti SET password_hash=%s WHERE email=%s AND attivo=1",
            (password_hash, email.lower()),
        )
        conn.commit()
        return cursor.rowcount == 1
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def visualizza_studenti_amministrazione():
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT s.ID, s.nome, s.cognome, u.email, s.cod_Classe, c.classe "
            "FROM Studenti s LEFT JOIN classi c ON c.ID=s.cod_Classe "
            "LEFT JOIN utenti u ON u.ruolo='studente' AND u.ID_riferimento=s.ID "
            "ORDER BY s.cognome, s.nome"
        )
        return [
            {"ID": riga[0], "nome": riga[1], "cognome": riga[2], "email": riga[3],
             "cod_classe": riga[4], "classe": riga[5]}
            for riga in cursor.fetchall()
        ]
    finally:
        cursor.close()
        conn.close()


def visualizza_professori_amministrazione():
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT p.ID, p.nome, p.cognome, u.email "
            "FROM Professori p LEFT JOIN utenti u ON u.ruolo='professore' AND u.ID_riferimento=p.ID "
            "ORDER BY p.cognome, p.nome"
        )
        return [{"ID": riga[0], "nome": riga[1], "cognome": riga[2], "email": riga[3]}
                for riga in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()


def visualizza_materie():
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT ID, nome FROM materie ORDER BY nome")
        return [{"ID": riga[0], "nome": riga[1]} for riga in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()


def assegnazione_professore(professore_id):
    professore_id = risolvi_professore_id(professore_id)
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT cod_Classe FROM professori_classi WHERE cod_Professore=%s", (int(professore_id),))
        classi = {riga[0] for riga in cursor.fetchall()}
        cursor.execute("SELECT cod_Materia FROM professori_materie WHERE cod_Professore=%s", (int(professore_id),))
        materie = {riga[0] for riga in cursor.fetchall()}
        return classi, materie
    finally:
        cursor.close()
        conn.close()


def assegna_studente_classe(studente_id, classe_id):
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        if classe_id:
            cursor.execute("UPDATE Studenti SET cod_Classe=%s WHERE ID=%s", (int(classe_id), int(studente_id)))
        else:
            cursor.execute("UPDATE Studenti SET cod_Classe=NULL WHERE ID=%s", (int(studente_id),))
        conn.commit()
        return cursor.rowcount == 1
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def aggiorna_assegnazioni_professore(professore_id, classi_ids, materie_ids):
    professore_id = risolvi_professore_id(professore_id)
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        professore_id = int(professore_id)
        cursor.execute("DELETE FROM professori_classi WHERE cod_Professore=%s", (professore_id,))
        for classe_id in classi_ids:
            cursor.execute("INSERT INTO professori_classi (cod_Professore, cod_Classe) VALUES (%s,%s)",
                           (professore_id, int(classe_id)))

        cursor.execute("DELETE FROM professori_materie WHERE cod_Professore=%s", (professore_id,))
        for materia_id in materie_ids:
            cursor.execute("INSERT INTO professori_materie (cod_Professore, cod_Materia) VALUES (%s,%s)",
                           (professore_id, int(materia_id)))
        conn.commit()
        return True
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def visualizza_voto(voto_id):
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT v.ID, v.voto, v.tipologia, v.peso, v.periodo, v.data_voto, v.descrizione, "
            "v.anno_scolastico, m.nome, CONCAT(s.nome, ' ', s.cognome) "
            "FROM voti v JOIN materie m ON m.ID=v.cod_Materia "
            "JOIN studenti s ON s.ID=v.cod_Studente WHERE v.ID=%s",
            (int(voto_id),),
        )
        riga = cursor.fetchone()
        if not riga:
            return None
        return {"ID": riga[0], "voto": riga[1], "tipologia": riga[2], "peso": riga[3],
                "periodo": riga[4], "data_voto": riga[5], "descrizione": riga[6],
                "anno_scolastico": riga[7], "materia": riga[8], "studente": riga[9]}
    finally:
        cursor.close()
        conn.close()


def modifica_voto(voto_id, voto, tipologia, peso, periodo, data_voto, descrizione):
    try:
        voto = float(voto)
        peso = float(peso)
        data_voto = date.fromisoformat(data_voto)
        if data_voto > date.today():
            return False, "La data del voto non può essere futura"
        if voto < 0 or voto > 10 or peso <= 0:
            return False, "Voto o peso non valido"
    except (TypeError, ValueError):
        return False, "Dati del voto non validi"

    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "UPDATE voti SET voto=%s, tipologia=%s, peso=%s, periodo=%s, data_voto=%s, descrizione=%s WHERE ID=%s",
            (voto, tipologia, peso, periodo, data_voto, (descrizione or '').strip() or None, int(voto_id)),
        )
        conn.commit()
        return cursor.rowcount == 1, "Voto modificato correttamente" if cursor.rowcount == 1 else "Voto non trovato"
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def risolvi_professore_id(professore_id):
    """Converte un ID account professore nell'ID del relativo profilo."""
    professore_id = int(professore_id)
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT ID_riferimento FROM utenti "
            "WHERE ID=%s AND ruolo='professore'",
            (professore_id,),
        )
        account = cursor.fetchone()
        if account and account[0] is not None:
            return int(account[0])
        cursor.execute("SELECT ID FROM Professori WHERE ID=%s", (professore_id,))
        profilo = cursor.fetchone()
        return int(profilo[0]) if profilo else professore_id
    finally:
        cursor.close()
        conn.close()


def visualizza_anno_scolastico_piu_recente():
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT v.anno_scolastico FROM voti v "
            "ORDER BY CAST(SUBSTRING_INDEX(REPLACE(v.anno_scolastico, '-', '/'), '/', 1) AS UNSIGNED) DESC, "
            "CAST(SUBSTRING_INDEX(REPLACE(v.anno_scolastico, '-', '/'), '/', -1) AS UNSIGNED) DESC "
            "LIMIT 1"
        )
        riga = cursor.fetchone()
        if not riga:
            return None
        return str(riga[0]).strip().replace("-", "/")
    finally:
        cursor.close()
        conn.close()