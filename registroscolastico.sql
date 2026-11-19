-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Host: 127.0.0.1
-- Creato il: Nov 13, 2026 alle 18:21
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
  `immagine` mediumblob NOT NULL,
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
-- Struttura stand-in per le viste `mediafinalemateria`
-- (Vedi sotto per la vista effettiva)
--
CREATE TABLE `mediafinalemateria` (
`cod_Studente` int(11)
,`nome` varchar(50)
,`cognome` varchar(50)
,`materia` varchar(50)
,`anno_scolastico` varchar(9)
,`media_finale` decimal(31,2)
);

-- --------------------------------------------------------

--
-- Struttura stand-in per le viste `mediageneraleannuale`
-- (Vedi sotto per la vista effettiva)
--
CREATE TABLE `mediageneraleannuale` (
`cod_Studente` int(11)
,`nome` varchar(50)
,`cognome` varchar(50)
,`anno_scolastico` varchar(9)
,`media_annuale` decimal(31,2)
);

-- --------------------------------------------------------

--
-- Struttura stand-in per le viste `mediageneraleperiodo`
-- (Vedi sotto per la vista effettiva)
--
CREATE TABLE `mediageneraleperiodo` (
`cod_Studente` int(11)
,`nome` varchar(50)
,`cognome` varchar(50)
,`anno_scolastico` varchar(9)
,`periodo` enum('trimestre','pentamestre')
,`media_generale` decimal(31,2)
);

-- --------------------------------------------------------

--
-- Struttura stand-in per le viste `mediamateriaperiodo`
-- (Vedi sotto per la vista effettiva)
--
CREATE TABLE `mediamateriaperiodo` (
`cod_Studente` int(11)
,`nome` varchar(50)
,`cognome` varchar(50)
,`cod_Materia` int(11)
,`materia` varchar(50)
,`anno_scolastico` varchar(9)
,`periodo` enum('trimestre','pentamestre')
,`media` decimal(31,2)
);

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
  `cod_Classe` int(11) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- --------------------------------------------------------

--
-- Struttura della tabella `utenti`
--

CREATE TABLE `utenti` (
  `ID` int(11) NOT NULL,
  `nome` varchar(50) NOT NULL,
  `cognome` varchar(50) NOT NULL,
  `email` varchar(150) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `ruolo` enum('gestore','base') NOT NULL DEFAULT 'base',
  `attivo` tinyint(1) DEFAULT 0,
  `token_version` int(11) DEFAULT 0,
  `data_registrazione` timestamp NOT NULL DEFAULT current_timestamp()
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
  `periodo` enum('trimestre','pentamestre') NOT NULL,
  `data_voto` date NOT NULL,
  `descrizione` text DEFAULT NULL,
  `anno_scolastico` varchar(9) NOT NULL
) ;

-- --------------------------------------------------------

--
-- Struttura per vista `mediafinalemateria`
--
DROP TABLE IF EXISTS `mediafinalemateria`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `mediafinalemateria`  AS SELECT `s`.`ID` AS `cod_Studente`, `s`.`nome` AS `nome`, `s`.`cognome` AS `cognome`, `m`.`nome` AS `materia`, `v`.`anno_scolastico` AS `anno_scolastico`, round(sum(`v`.`voto` * `v`.`peso`) / sum(`v`.`peso`),2) AS `media_finale` FROM ((`voti` `v` join `studenti` `s` on(`v`.`cod_Studente` = `s`.`ID`)) join `materie` `m` on(`v`.`cod_Materia` = `m`.`ID`)) GROUP BY `s`.`ID`, `s`.`nome`, `s`.`cognome`, `m`.`ID`, `m`.`nome`, `v`.`anno_scolastico` ;

-- --------------------------------------------------------

--
-- Struttura per vista `mediageneraleannuale`
--
DROP TABLE IF EXISTS `mediageneraleannuale`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `mediageneraleannuale`  AS SELECT `s`.`ID` AS `cod_Studente`, `s`.`nome` AS `nome`, `s`.`cognome` AS `cognome`, `v`.`anno_scolastico` AS `anno_scolastico`, round(sum(`v`.`voto` * `v`.`peso`) / sum(`v`.`peso`),2) AS `media_annuale` FROM (`voti` `v` join `studenti` `s` on(`v`.`cod_Studente` = `s`.`ID`)) GROUP BY `s`.`ID`, `s`.`nome`, `s`.`cognome`, `v`.`anno_scolastico` ;

-- --------------------------------------------------------

--
-- Struttura per vista `mediageneraleperiodo`
--
DROP TABLE IF EXISTS `mediageneraleperiodo`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `mediageneraleperiodo`  AS SELECT `s`.`ID` AS `cod_Studente`, `s`.`nome` AS `nome`, `s`.`cognome` AS `cognome`, `v`.`anno_scolastico` AS `anno_scolastico`, `v`.`periodo` AS `periodo`, round(sum(`v`.`voto` * `v`.`peso`) / sum(`v`.`peso`),2) AS `media_generale` FROM (`voti` `v` join `studenti` `s` on(`v`.`cod_Studente` = `s`.`ID`)) GROUP BY `s`.`ID`, `s`.`nome`, `s`.`cognome`, `v`.`anno_scolastico`, `v`.`periodo` ;

-- --------------------------------------------------------

--
-- Struttura per vista `mediamateriaperiodo`
--
DROP TABLE IF EXISTS `mediamateriaperiodo`;

CREATE ALGORITHM=UNDEFINED DEFINER=`root`@`localhost` SQL SECURITY DEFINER VIEW `mediamateriaperiodo`  AS SELECT `s`.`ID` AS `cod_Studente`, `s`.`nome` AS `nome`, `s`.`cognome` AS `cognome`, `m`.`ID` AS `cod_Materia`, `m`.`nome` AS `materia`, `v`.`anno_scolastico` AS `anno_scolastico`, `v`.`periodo` AS `periodo`, round(sum(`v`.`voto` * `v`.`peso`) / sum(`v`.`peso`),2) AS `media` FROM ((`voti` `v` join `studenti` `s` on(`v`.`cod_Studente` = `s`.`ID`)) join `materie` `m` on(`v`.`cod_Materia` = `m`.`ID`)) GROUP BY `s`.`ID`, `s`.`nome`, `s`.`cognome`, `m`.`ID`, `m`.`nome`, `v`.`anno_scolastico`, `v`.`periodo` ;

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
  ADD UNIQUE KEY `email` (`email`);

--
-- Indici per le tabelle `voti`
--
ALTER TABLE `voti`
  ADD PRIMARY KEY (`ID`),
  ADD KEY `cod_Studente` (`cod_Studente`),
  ADD KEY `cod_Materia` (`cod_Materia`);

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
-- Limiti per la tabella `studenti`
--
ALTER TABLE `studenti`
  ADD CONSTRAINT `studenti_ibfk_1` FOREIGN KEY (`cod_Classe`) REFERENCES `classi` (`ID`);

--
-- Limiti per la tabella `voti`
--
ALTER TABLE `voti`
  ADD CONSTRAINT `voti_ibfk_1` FOREIGN KEY (`cod_Studente`) REFERENCES `studenti` (`ID`),
  ADD CONSTRAINT `voti_ibfk_2` FOREIGN KEY (`cod_Materia`) REFERENCES `materie` (`ID`);
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
