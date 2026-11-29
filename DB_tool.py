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
        if ruolo == "base":
            if not data_nascita or not sesso or not cod_classe:
                return False
            sesso_db = {"maschio": "M", "femmina": "F", "altro": "Altro"}.get(sesso.lower(), sesso)
            cursor.execute("SELECT ID FROM Studenti WHERE email=%s", (email.lower(),))
            if cursor.fetchone():
                return False
            cursor.execute(
                "INSERT INTO Studenti (nome, cognome, email, password_hash, attivo, data_nascita, sesso, cod_Classe) "
                "VALUES (%s, %s, %s, %s, 0, %s, %s, %s)",
                (nome, cognome, email.lower(), password_hash, data_nascita, sesso_db, cod_classe),
            )
        else:
            cursor.execute("SELECT ID FROM Professori WHERE email=%s", (email.lower(),))
            if cursor.fetchone():
                return False
            cursor.execute(
                "INSERT INTO Professori (nome, cognome, email, password_hash, attivo) "
                "VALUES (%s, %s, %s, %s, 0)",
                (nome, cognome, email.lower(), password_hash),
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
            "SELECT nome, cognome FROM Studenti WHERE email=%s AND attivo=0",
            (email.lower(),),
        )
        utente = cursor.fetchone()
        if not utente:
            cursor.execute(
                "SELECT nome, cognome FROM Professori WHERE email=%s AND attivo=0",
                (email.lower(),),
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
        cursor.execute("UPDATE Studenti SET attivo=1 WHERE email=%s AND attivo=0", (email.lower(),))
        if cursor.rowcount == 1:
            conn.commit()
            return True

        cursor.execute("UPDATE Professori SET attivo=1 WHERE email=%s AND attivo=0", (email.lower(),))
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
            "SELECT ID, nome, cognome, email, password_hash, attivo "
            "FROM Studenti WHERE email=%s",
            (email.lower(),),
        )
        utente = cursor.fetchone()
        ruolo = "base"

        if not utente:
            cursor.execute(
                "SELECT ID, nome, cognome, email, password_hash, attivo "
                "FROM Professori WHERE email=%s",
                (email.lower(),),
            )
            utente = cursor.fetchone()
            ruolo = "gestore"

        if not utente or not utente[5]:
            return None

        password_archiviata = utente[4]
        if password_archiviata.startswith(("scrypt:", "pbkdf2:", "argon2:")):
            password_corretta = check_password_hash(password_archiviata, password)
        else:
            password_corretta = hmac.compare_digest(password_archiviata, password)

        if not password_corretta:
            return None

        return {
            "ID": utente[0],
            "nome": utente[1],
            "cognome": utente[2],
            "email": utente[3],
            "ruolo": ruolo,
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
        studenti = esegui_select(cursor, "SELECT ID, nome, cognome, email, 'base' AS ruolo, attivo FROM Studenti ORDER BY cognome, nome")
        professori = esegui_select(cursor, "SELECT ID, nome, cognome, email, 'gestore' AS ruolo, attivo FROM Professori ORDER BY cognome, nome")
        return studenti + professori
    finally:
        cursor.close()
        conn.close()


def visualizza_utenti_base():
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        return esegui_select(
            cursor,
            "SELECT ID, nome, cognome, email, 'base' AS ruolo, attivo "
            "FROM Studenti ORDER BY cognome, nome",
        )
    finally:
        cursor.close()
        conn.close()


def modifica_utente(utente_id, nome, cognome, email, ruolo, attivo=True, password=None):
    utente_id = int(utente_id)
    ruolo = ruolo.strip().lower()
    attivo = 1 if attivo else 0
    if ruolo not in {"base", "gestore"}:
        return False

    conn = connetti_database()
    cursor = conn.cursor()
    try:
        tabella = "Studenti" if ruolo == "base" else "Professori"
        if password:
            password_hash = generate_password_hash(password, method="scrypt")
            cursor.execute(
                f"UPDATE {tabella} SET nome=%s, cognome=%s, email=%s, attivo=%s, password_hash=%s WHERE ID=%s",
                (nome.strip(), cognome.strip(), email.strip().lower(), attivo, password_hash, utente_id),
            )
        else:
            cursor.execute(
                f"UPDATE {tabella} SET nome=%s, cognome=%s, email=%s, attivo=%s WHERE ID=%s",
                (nome.strip(), cognome.strip(), email.strip().lower(), attivo, utente_id),
            )
        conn.commit()
        return cursor.rowcount == 1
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
        cursor.execute("DELETE FROM Studenti WHERE ID=%s", (int(utente_id),))
        if cursor.rowcount == 0:
            cursor.execute("DELETE FROM Professori WHERE ID=%s", (int(utente_id),))
        conn.commit()
        return cursor.rowcount == 1
    except mysql.connector.Error:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def visualizza_materie_professore(professore_id):
    conn = connetti_database()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT m.ID, m.nome FROM materie m "
            "JOIN professori_materie pm ON pm.cod_Materia=m.ID "
            "WHERE pm.cod_Professore=%s ORDER BY m.nome",
            (int(professore_id),),
        )
        return [{"ID": riga[0], "nome": riga[1]} for riga in cursor.fetchall()]
    finally:
        cursor.close()
        conn.close()


def visualizza_studenti_professore(professore_id, anno_scolastico):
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
                    nome_utente=None, cognome_utente=None, professore_id=None):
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
        cursor.execute("SELECT ID, attivo FROM Studenti WHERE email=%s", (email.lower(),))
        studente = cursor.fetchone()

        if studente:
            if studente[1]:
                return False
            cursor.execute(
                "UPDATE Studenti SET nome=%s, cognome=%s, password_hash=%s, attivo=1, "
                "data_nascita=%s, sesso=%s, cod_Classe=%s WHERE ID=%s",
                (nome, cognome, password_hash, data_nascita, sesso_db, cod_classe, studente[0]),
            )
        else:
            cursor.execute(
                "INSERT INTO Studenti "
                "(nome, cognome, email, password_hash, attivo, data_nascita, sesso, cod_Classe) "
                "VALUES (%s, %s, %s, %s, 1, %s, %s, %s)",
                (nome, cognome, email.lower(), password_hash, data_nascita, sesso_db, cod_classe),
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
            cursor.execute(
                "SELECT ID, classe, anno_scolastico FROM classi "
                "WHERE anno_scolastico=%s ORDER BY classe",
                (anno_scolastico,),
            )
        else:
            cursor.execute(
                "SELECT ID, classe, anno_scolastico FROM classi "
                "ORDER BY anno_scolastico DESC, classe"
            )
        return [
            {"ID": riga[0], "classe": riga[1], "anno_scolastico": riga[2]}
            for riga in cursor.fetchall()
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