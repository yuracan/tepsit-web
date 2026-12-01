-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Creato il: Dic 01, 2026 alle 22:41
-- Versione del server: 10.4.32-MariaDB
-- Versione PHP: 8.0.30

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Database: `registroscolastico`
--

-- --------------------------------------------------------

--
-- Struttura della tabella `classi`
--

CREATE TABLE `classi` (
  `ID` int(11) NOT NULL,
  `classe` varchar(20) NOT NULL,
  `anno_scolastico` varchar(9) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Struttura della tabella `immaginistudenti`
--

CREATE TABLE `immaginistudenti` (
  `ID` int(11) NOT NULL,
  `cod_Studente` int(11) NOT NULL,
  `immagine` longblob NOT NULL,
  `tipo_mime` varchar(50) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Struttura della tabella `materie`
--

CREATE TABLE `materie` (
  `ID` int(11) NOT NULL,
  `nome` varchar(50) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Struttura della tabella `professori`
--

CREATE TABLE `professori` (
  `ID` int(11) NOT NULL,
  `nome` varchar(50) NOT NULL,
  `cognome` varchar(50) NOT NULL,
  `email` varchar(100) DEFAULT NULL,
  `telefono` varchar(20) DEFAULT NULL,
  `password_hash` varchar(255) DEFAULT NULL,
  `attivo` tinyint(1) NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Struttura della tabella `professori_classi`
--

CREATE TABLE `professori_classi` (
  `ID` int(11) NOT NULL,
  `cod_Professore` int(11) NOT NULL,
  `cod_Classe` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Struttura della tabella `professori_materie`
--

CREATE TABLE `professori_materie` (
  `ID` int(11) NOT NULL,
  `cod_Professore` int(11) NOT NULL,
  `cod_Materia` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Struttura della tabella `studenti`
--

CREATE TABLE `studenti` (
  `ID` int(11) NOT NULL,
  `nome` varchar(50) NOT NULL,
  `cognome` varchar(50) NOT NULL,
  `data_nascita` date NOT NULL,
  `sesso` enum('M','F','Altro') NOT NULL,
  `cod_Classe` int(11) NOT NULL,
  `email` varchar(100) DEFAULT NULL,
  `password_hash` varchar(255) DEFAULT NULL,
  `attivo` tinyint(1) NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Struttura della tabella `utenti`
--

CREATE TABLE `utenti` (
  `ID` int(11) NOT NULL,
  `email` varchar(100) NOT NULL,
  `password_hash` varchar(255) DEFAULT NULL,
  `ruolo` enum('studente','professore','admin') NOT NULL,
  `ID_riferimento` int(11) DEFAULT NULL,
  `attivo` tinyint(1) NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Struttura della tabella `voti`
--

CREATE TABLE `voti` (
  `ID` int(11) NOT NULL,
  `voto` decimal(4,2) NOT NULL,
  `tipologia` enum('scritto','pratico','orale') NOT NULL,
  `peso` decimal(4,2) NOT NULL DEFAULT 1.00,
  `cod_Studente` int(11) NOT NULL,
  `cod_Materia` int(11) NOT NULL,
  `cod_Professore` int(11) NOT NULL,
  `periodo` enum('trimestre','pentamestre') NOT NULL,
  `data_voto` date NOT NULL,
  `descrizione` text DEFAULT NULL,
  `anno_scolastico` varchar(9) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Indici per le tabelle scaricate
--

--
-- Indici per le tabelle `classi`
--
ALTER TABLE `classi`
  ADD PRIMARY KEY (`ID`);

--
-- Indici per le tabelle `immaginistudenti`
--
ALTER TABLE `immaginistudenti`
  ADD PRIMARY KEY (`ID`),
  ADD KEY `cod_Studente` (`cod_Studente`);

--
-- Indici per le tabelle `materie`
--
ALTER TABLE `materie`
  ADD PRIMARY KEY (`ID`),
  ADD UNIQUE KEY `nome` (`nome`);

--
-- Indici per le tabelle `professori`
--
ALTER TABLE `professori`
  ADD PRIMARY KEY (`ID`),
  ADD UNIQUE KEY `email` (`email`);

--
-- Indici per le tabelle `professori_classi`
--
ALTER TABLE `professori_classi`
  ADD PRIMARY KEY (`ID`),
  ADD UNIQUE KEY `professore_classe_univoca` (`cod_Professore`,`cod_Classe`),
  ADD KEY `cod_Classe` (`cod_Classe`);

--
-- Indici per le tabelle `professori_materie`
--
ALTER TABLE `professori_materie`
  ADD PRIMARY KEY (`ID`),
  ADD UNIQUE KEY `professore_materia_univoca` (`cod_Professore`,`cod_Materia`),
  ADD KEY `cod_Materia` (`cod_Materia`);

--
-- Indici per le tabelle `studenti`
--
ALTER TABLE `studenti`
  ADD PRIMARY KEY (`ID`),
  ADD KEY `cod_Classe` (`cod_Classe`);

--
-- Indici per le tabelle `utenti`
--
ALTER TABLE `utenti`
  ADD PRIMARY KEY (`ID`),
  ADD UNIQUE KEY `email` (`email`),
  ADD UNIQUE KEY `utente_ruolo_riferimento` (`ruolo`,`ID_riferimento`);

--
-- Indici per le tabelle `voti`
--
ALTER TABLE `voti`
  ADD PRIMARY KEY (`ID`),
  ADD KEY `cod_Studente` (`cod_Studente`),
  ADD KEY `cod_Materia` (`cod_Materia`),
  ADD KEY `cod_Professore` (`cod_Professore`);

--
-- AUTO_INCREMENT per le tabelle scaricate
--

--
-- AUTO_INCREMENT per la tabella `classi`
--
ALTER TABLE `classi`
  MODIFY `ID` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT per la tabella `immaginistudenti`
--
ALTER TABLE `immaginistudenti`
  MODIFY `ID` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT per la tabella `materie`
--
ALTER TABLE `materie`
  MODIFY `ID` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT per la tabella `professori`
--
ALTER TABLE `professori`
  MODIFY `ID` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT per la tabella `professori_classi`
--
ALTER TABLE `professori_classi`
  MODIFY `ID` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT per la tabella `professori_materie`
--
ALTER TABLE `professori_materie`
  MODIFY `ID` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT per la tabella `studenti`
--
ALTER TABLE `studenti`
  MODIFY `ID` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT per la tabella `utenti`
--
ALTER TABLE `utenti`
  MODIFY `ID` int(11) NOT NULL AUTO_INCREMENT;

--
-- AUTO_INCREMENT per la tabella `voti`
--
ALTER TABLE `voti`
  MODIFY `ID` int(11) NOT NULL AUTO_INCREMENT;

--
-- Limiti per le tabelle scaricate
--

--
-- Limiti per la tabella `immaginistudenti`
--
ALTER TABLE `immaginistudenti`
  ADD CONSTRAINT `immaginistudenti_ibfk_1` FOREIGN KEY (`cod_Studente`) REFERENCES `studenti` (`ID`) ON DELETE CASCADE;

--
-- Limiti per la tabella `professori_classi`
--
ALTER TABLE `professori_classi`
  ADD CONSTRAINT `professori_classi_ibfk_1` FOREIGN KEY (`cod_Professore`) REFERENCES `professori` (`ID`) ON DELETE CASCADE,
  ADD CONSTRAINT `professori_classi_ibfk_2` FOREIGN KEY (`cod_Classe`) REFERENCES `classi` (`ID`) ON DELETE CASCADE;

--
-- Limiti per la tabella `professori_materie`
--
ALTER TABLE `professori_materie`
  ADD CONSTRAINT `professori_materie_ibfk_1` FOREIGN KEY (`cod_Professore`) REFERENCES `professori` (`ID`) ON DELETE CASCADE,
  ADD CONSTRAINT `professori_materie_ibfk_2` FOREIGN KEY (`cod_Materia`) REFERENCES `materie` (`ID`) ON DELETE CASCADE;

--
-- Limiti per la tabella `studenti`
--
ALTER TABLE `studenti`
  ADD CONSTRAINT `studenti_ibfk_1` FOREIGN KEY (`cod_Classe`) REFERENCES `classi` (`ID`);

--
-- Limiti per la tabella `voti`
--
ALTER TABLE `voti`
  ADD CONSTRAINT `voti_ibfk_1` FOREIGN KEY (`cod_Studente`) REFERENCES `studenti` (`ID`),
  ADD CONSTRAINT `voti_ibfk_2` FOREIGN KEY (`cod_Materia`) REFERENCES `materie` (`ID`),
  ADD CONSTRAINT `voti_ibfk_3` FOREIGN KEY (`cod_Professore`) REFERENCES `professori` (`ID`);
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
