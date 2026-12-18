#!/usr/bin/env python3
"""P(gioca) da 4 fonti editoriali + floor di mercato; P(gol) media bwin+snai; indice di rilevanza."""
import json, os, sys
from statistics import mean
S = json.load(open('/tmp/mstate.json'))
# Statistiche stagionali (media voto e fantamedia) da parse_statistiche.py, se disponibili.
ST = {}
if os.path.exists('statistiche.json'):
    ST = json.load(open('statistiche.json'))
# --- Tabella bonus/malus della lega di Luca ------------------------------------------
# Presa dal regolamento della sua lega, non dai valori standard: qui gol subito vale -1
# (non -0.5) e la porta inviolata +1 (non 3, che era un peso arbitrario).
B_GOL        =  3.0    # gol segnato, rigore segnato incluso (le quote "marcatore" li contano gia)
B_ASSIST     =  1.0    # assist, gold e soft valgono tutti 1
B_CLEANSHEET =  1.0    # porta inviolata
B_GOLSUBITO  = -1.0    # per ogni gol subito (portiere)
B_RIGPARATO  =  3.0    # rigore parato
B_AMMONIZ    = -0.5
B_ESPULS     = -1.0
B_GOLVITT    =  0.5    # gol della vittoria (quello del pareggio vale 0)
P_RIG_PARATO = 0.035   # probabilita che un portiere pari un rigore in una partita
R_ROSSO      = 0.06    # espulsioni per ogni ammonizione attesa (rapporto storico)
Q_DECISIVO   = 0.30    # quota dei gol che risultano "della vittoria"
# Non modellati, perche non prevedibili dalle quote: player of the match (+1),
# autogol (-2), rigore sbagliato (-3). Sono eventi rari o non quotati.

# --- Pesi del punteggio finale (vedi METODO.md par. 5-ter) --------------------------
# Fanta atteso = P_gioca * (6.0 + W_MV * (MV_attesa - 6.0)) + W_Q * IR
# Il 6.0 e comune a tutti e non ordina nulla: a ordinare sono P_gioca, lo scarto di MV
# rispetto a 6 e l'IR. Misurato sulla 4a giornata: lo scarto medio della MV da 6.00 e 0.13,
# quello dell'IR da 0 e 0.82 — le quote sono ~6 volte piu informative dello storico.
# W_Q deve restare 1.0: l'IR e gia espresso in punti fanta secondo la tabella della lega,
# quindi moltiplicarlo gonfia la scala e il numero smette di significare "punti attesi".
# Con W_Q=2.5 la media dei 25 saliva a 7.50 contro una fantamedia reale di 6.30, e difensori
# e centrocampisti arrivavano a 9, valori che nessuno di loro fa.
# Per dare piu peso alla prospettiva si abbassa W_MV, non si alza W_Q.
W_MV = 0.5          # peso dello scarto di media voto: dimezzato perche su 2-3 presenze e rumoroso
W_Q  = 1.0          # peso delle quote: 1.0 mantiene la scala in punti fanta reali
R_PANCHINA = 5.5    # rendimento atteso di chi subentra col cambio automatico
K_SHRINK = 3.0      # con poche presenze la MV e rumorosa: si tira verso 6.0 (k = presenze equivalenti)
MV_BASE = 6.0
W = {'fc': .28, 'sf': .22, 'gz': .30, 'sky': .20}   # pesi fonti editoriali
STALE = .5                                           # moltiplicatore per dato piu vecchio di 48h
CAP = {'A': [(.35,.92),(.25,.80),(.18,.65),(.12,.50)],
       'C': [(.20,.90),(.14,.75),(.10,.60),(.06,.45)],
       'D': [(.09,.90),(.06,.75),(.04,.60),(.025,.45)]}
MODULO = {'P': 1, 'D': 3, 'C': 4, 'A': 3}            # 3-4-3
# Se esiste giocatori_input.json (prodotto da componi.py nel workflow automatico) la lista
# viene letta da li; altrimenti si usa quella qui sotto, compilata a mano nella passata locale.
# `python3 giocatori.py locale` ignora il JSON prodotto dal workflow e usa la lista qui sotto,
# che nella passata locale contiene anche le quote di bwin e Snai.
P_AUTO = None
if 'locale' not in sys.argv and os.path.exists('giocatori_input.json'):
    P_AUTO = [tuple(r) for r in json.load(open('giocatori_input.json'))['giocatori']]
# nome, ruolo, squadra, match, fc, sf, gz, sky, q_gol_bwin, q_gol_snai, q_ass_bwin, q_amm_bwin, gz_vecchia, nota
# Aggiornato 30/10 14:55 (passata locale, giornata 10: Bologna-Monza sab 31/10 - Atalanta-Parma lun 02/11).
# Alle 14:55: Gazzetta, fantacalcio.it, statistiche, SosFanta e Sky (14:16) invariati per i 25; Snai identico
#   (1X2, O/U, marcatori); bwin identico su 1X2/O/U, ritoccati cartellino Pavlovic 3.60 e Pellegrino 4.75,
#   assist Kolo Muani 7.25. bwin ha aperto i marcatori di Como-Venezia: Chalobah non quotato (coerente).
# GAZZETTA e FANTACALCIO.IT copiate da gz.json/fc.json (25/25; Gazzetta 28/10 19:53 - 30/10 13:47,
#   fantacalcio.it Milan-Inter 14:08), TRANNE Martinez Jo.: i parser lo agganciano a Lautaro (indisponibile).
#   Pagine: Gazzetta "1 Martinez" in panchina (0.12), fantacalcio.it ballottaggio Provedel 55 / Martinez 45.
# PASSATA 30/10 15:35: Gazzetta, fantacalcio.it, SosFanta e Sky (14:16) identici alle 14:55. bwin (15:40)
#   1X2/O-U invariati, cartellini Martinez 7.75, Provedel 8.25, Skorupski 9.75, Pavlovic 3.70, Pellegrino 4.80,
#   assist Pellegrino 6.25; mercati giocatore aperti ora anche su Atalanta-Parma (nessuno dei 25). Snai marcatori
#   identici; 1X2/O-U mossi su Bologna-Monza, Frosinone-Torino, Lazio-Cagliari, Juventus-Napoli, Sassuolo-Fiorentina.
# PASSATA 30/10 16:35: Gazzetta, fantacalcio.it, statistiche, SosFanta e Sky (14:16) identici. bwin (16:40) 1X2 mossi su
#   7 partite (Bologna-Monza, Udinese-Roma, Como-Venezia, Frosinone-Torino, Lazio-Cagliari, Lecce-Genoa, Sassuolo-Fiorentina),
#   Alajbegovic marcatore 4.10 e assist 5.00, Kolo Muani assist 7.00, ritoccati cartellini e assist di Bernardeschi e Pellegrino.
#   Snai (16:42) Pulisic 3.25 e Kolo Muani 3.00 marcatore, 1X2 Lazio-Cagliari 1.42/4.50/7.50.
# PASSATA 30/10 17:35: Gazzetta, fantacalcio.it, statistiche e SosFanta identici; Sky aggiornata alle 17:13 ma identica
#   per i 25. bwin (17:40) 1X2/O-U, marcatori e assist invariati; cartellini Martinez 7.50, Lulli 5.25, Comuzzo 4.33,
#   Pavlovic 3.80, Alajbegovic 5.00, Bernardeschi 4.75, Ramos 4.50, Thuram 4.10. Snai (17:42) Kolo Muani 3.25 e
#   Colombo 3.25 marcatore, O/U Lecce-Genoa 2.25/1.57.
# PASSATA 30/10 19:20: Gazzetta aggiornata 18:44-19:15 -> Martinez-Provedel 80-20 (il parser aggancia ancora
#   Lautaro: valore letto in pagina), Doekhi titolare, Vojvoda 55%, Colombo 55%. fantacalcio.it (Inter 19:03)
#   Martinez Jo. 75 / Provedel 25 (stesso omonimo nel parser), Lulli 45%. SosFanta e Sky (18:28) invariati.
#   estrai_quote.js corretto: l'etichetta "Slide 1 of 1" sfasava di una posizione assist e cartellini;
#   bwin riletto per intero (Milan-Inter, Sassuolo-Fiorentina, Atalanta-Parma solo dalla pagina Italia).
#   bwin 1X2 Udinese-Roma 5.00/4.20/1.57; Gallo 16.00, Pellegrino 2.80. Snai 1X2 Udinese-Roma e Lecce-Genoa;
#   marcatori Snai invariati.
# PASSATA 31/10 10:22: Gazzetta (fino 31/10 01:26) Lulli-Molina 60-40, Boga-Woltemade 60-40 (Juve col tridente
#   Zhegrova-Kolo Muani-Boga), Martinez-Provedel ancora 80-20. fantacalcio.it (Inter 08:27) Martinez 60 / Provedel 40
#   (parser aggancia Lautaro: valori letti in pagina), Lulli 55%. SosFanta: Martinez 95, Pulisic 95, Bernardeschi 95.
#   Sky (31/10 10:05) invariata. bwin (10:40, cds-api) e Snai (10:45): 1X2/O-U di tutte e 10, marcatori Snai
#   Bernardeschi 2.50 e Pulisic 3.50; Doekhi ancora assente da bwin (Snai 9.00).
# SKY: ora sulla giornata 10 (aggiornata 30/10 13:37, poi 14:16). Nessun ballottaggio fra i 25: titolare 0.90, fuori
#   dall'undici 0.12, indisponibile 0.0. Inter con Josep Martinez in porta (Provedel fuori).
# SOSFANTA: lista-formazioni, partite 31/10-02/11, riletta 30/10 14:15: portiere Inter ribaltato,
#   Martinez 55 / Provedel 45 (stamattina 5/95).
# QUOTE: bwin 30/10 14:20 via cds-api fixture-view (10 partite; mercati giocatore aperti su 8, mancano
#   Como-Venezia e Atalanta-Parma). Lazio-Cagliari aperta ora: Doekhi ASSENTE (ci sono Sutalo e Provstgaard).
#   Snai 30/10 14:22-14:26: lista + 9 schede evento.
# CHALOBAH: Snai lo quota 7.50 marcatore in Como-Venezia, ma e indisponibile per tutte e 4 le fonti
#   (override METODO §1): quota NON caricata, altrimenti il floor lo rimetterebbe in campo.
#   Alle 14:55 bwin ha aperto i marcatori di Como-Venezia e NON lo quota: conferma l'indisponibilita.
# Omonimi scartati: Leonardo Colombo / "COLOMBO L." di Bologna-Monza (Monza).
# --- Note della giornata 9 (storiche) ---
# Alle 17:22 gz.json/fc.json/statistiche.json identici alla passata delle 16:10. NOVITA:
# - SKY aggiornata alle 17:09: Juventus 3-5-1-1 con Alajbegovic nell'undici e Kolo Muani fuori, con
#   ballottaggio esplicito "Kolo Muani e in ballottaggio con Alajbegovic" -> Alajbegovic 0.62, Kolo Muani 0.38.
# - SOSFANTA riletta alle 17:24: ballottaggi nuovi Kolo Muani-Alajbegovic 51-49 (erano 95/5) e
#   Cisse-Pulisic 51-49 (Pulisic era 95). Ramos G. resta 51%, il resto invariato.
# GAZZETTA e FANTACALCIO.IT ricopiate da gz.json/fc.json (25/25 risolti; Gazzetta aggiornata 26/10 18:47 -
#   27/10 13:10, nessuna partita oltre le 48h; fantacalcio.it fino alle 15:00). Rispetto alla P precedente
#   fantacalcio.it vale Pulisic 55% (era 40), Ramos G. 65% (era 90), Kolo Muani 60% (era 90). TRANNE:
# - Martinez Jo. e Provedel: i parser agganciano Martinez a "Lautaro Martinez" (indisponibile) e lo
#   danno a 0. Valori veri letti sulle pagine: Gazzetta "1 Martinez" in panchina (0.12), Provedel titolare;
#   fantacalcio.it (27/10 09:51) Provedel 70% / Martinez Jo. 30% ("Provedel preferito a Martinez").
# - Ramos G.: Gazzetta lo mette in panchina con ballottaggio a tre "Hutchinson-Camarda-Ramos 40-35-25%"
#   ("Cisse in vantaggio su Ramos"); il parser legge 35%, il valore di Ramos e 25% -> 0.25.
# SKY: giornata 9 (aggiornata 27/10 17:09). Unico ballottaggio in pagina Kolo Muani-Alajbegovic (0.38/0.62);
#   per gli altri titolare 0.90, fuori dall'undici 0.12, indisponibili per tutte le altre fonti 0.0.
# SOSFANTA: lista-formazioni, partite 27-29/10 (giornata 9), riletta 27/10 17:24
#   (Lulli 95%, Doekhi 45%, Politano 95%, Ramos 51%, Pulisic 49%, Provedel 51/Martinez 49, Thuram 45%).
# QUOTE: bwin letto il 27/10 alle 17:25 via API della pagina (cds-api fixture-view, fixture
#   2:7896045-7896994; 1X2 = "Risultato della partita", anytime = "Segna in qualsiasi momento",
#   assist = "1 o più assist", cartellino = "Riceve un cartellino"), tutte e 10 le partite.
# Snai letto il 27/10 17:26-17:28 (lista + 10 schede evento): marcatori presenti su tutte e 10 le partite.
# COLOMBO: sparito dai mercati bwin di Genoa-Juventus (era 4.00), ancora quotato da Snai 5.00; in panchina
#   per Gazzetta e Sky. Il "COLOMBO L." 12.00 Snai di Monza-Napoli e l'omonimo del Monza, scartato.
# ALAJBEGOVIC: Gazzetta ora 40% (ballottaggio con Gatti); panchina per fantacalcio.it, SosFanta (5%) e Sky,
#   ma bwin 3.50 / Snai 3.25 come marcatore (quota da titolare): conflitto gestito dal floor di METODO §2-bis.
# Kone M., Chalobah, Gudmundsson A., Jones C., Gonzalez N.: indisponibili per Gazzetta, fantacalcio.it e
#   SosFanta, fuori dall'undici Sky; nessuno dei due book li quota.
# Omonimi scartati: "Lautaro Martinez" (attaccante Inter), "Thuram K." (Juventus, infortunato).
# Alajbegovic e' "Kerim" su entrambi i book. Provedel ora quotato da bwin solo come cartellino (12.00).
# ===== GIORNATA 11 — passata locale 05/11/2026 13:15 (Venezia-Udinese ven 06/11 - Fiorentina-Juventus dom 08/11) =====
# GAZZETTA e FANTACALCIO.IT copiate da gz.json/fc.json (25/25; Gazzetta 04/11 12:43 - 05/11 12:47).
# SOSFANTA: lista-formazioni, partite 06-08/11 (giornata 11), letta 05/11 13:05.
# SKY: NON disponibile (la pagina e ancora sulla giornata 10, aggiornata 02/11 20:48) -> None, pesi rinormalizzati.
# QUOTE: Snai 05/11 13:12-13:14 (lista + 9 schede evento; marcatori aperti su tutte). bwin NON letto:
#   col pannello browser nascosto la griglia partite non si disegna (10 segnaposto vuoti, nessun link evento)
#   e la lettura diretta dell'API cds-api e stata negata dal classificatore dei permessi -> assist e cartellini n.d.
# Kone M. (Snai 5.00), Chalobah (12.00), Jones C. (6.00): quotati da Snai ma indisponibili per Gazzetta
#   (override METODO §1) -> quote NON caricate, altrimenti il floor li rimetterebbe in campo.
# "COLOMBO L." di Genoa-Milan e Lorenzo Colombo del Genoa (l'omonimo Leonardo e del Monza, che gioca con l'Atalanta).
# ===== GIORNATA 11 — passata locale 05/11/2026 16:55 =====
# gz.json/fc.json identici alla passata delle 13:15 (git diff vuoto, Gazzetta sempre 04/11 12:43 - 05/11 12:47);
#   SosFanta riletta 05/11 16:56: invariata. Sky ancora sulla giornata 10 (02/11 20:48) -> None.
# bwin LETTO (16:57-17:00) dalle schede evento: 1X2 e O/U 2.5 dal tab Tutto, marcatori/assist/cartellini
#   con estrai_quote.js. La lista partite col pannello nascosto mostra i link ma non le quote.
#   Fiorentina-Juventus e Monza-Atalanta non ancora in palinsesto bwin -> Juventus/Fiorentina solo Snai.
# Snai: lista 1X2/O-U riletta 17:00; marcatori Fiorentina-Juventus riletti (invariati), gli altri dalle 13:12.
# Omonimi scartati su bwin: "Lautaro Martinez" (Inter), "Ismael Kone" (Roma-Sassuolo, non Manu Kone).
# Assenti dai mercati bwin coerentemente con le fonti: Jones C., Chalobah, Gudmundsson A., Kone M., Doekhi.
# COLOMBO assente da tutti i mercati bwin di Genoa-Milan (come in G10), Snai 4.50.
# ===== GIORNATA 11 — passata locale 06/11/2026 10:10 =====
# GAZZETTA aggiornata 06/11 08:47-10:00 (gz.json/fc.json ricopiati, 25/25): Lulli 40% (era titolare),
#   Colombo 55% (era titolare), Jones C. in panchina (era indisponibile). fantacalcio.it invariato.
# SOSFANTA riletta 06/11 ~10:20: Pavlovic 70 (Bartesaghi 30), Pulisic 95, Bernardeschi 70 (Orsolini 30),
#   Pellegrino 95, Kolo Muani 95. Il "Colombo L." in ballottaggio con Akinsanmiro e l'omonimo del Monza:
#   Lorenzo Colombo non e nel Genoa di SosFanta -> 0.05.
# SKY ora sulla giornata 11 (aggiornata 06/11 09:18), letta via browser pagina per pagina (WebFetch
#   restituisce solo la squadra di casa). Nessun ballottaggio fra i 25: titolare 0.90, riserva 0.12,
#   indisponibile 0.0. Lulli, Doekhi, Provedel, Colombo, Jones C. (in dubbio), Chalobah (in dubbio),
#   Kone M. (in dubbio) fra le riserve; Gudmundsson e Nico Gonzalez indisponibili.
# QUOTE bwin 06/11 10:30 su 7 partite (schede evento). Inter-Como, Monza-Atalanta e Fiorentina-Juventus
#   NON in palinsesto bwin stamattina: per Inter-Como restano le quote bwin del 05/11 17:00 (ultima
#   rilevazione reale: Thuram 2.15, assist 5.25, cartellini Thuram 4.10 e Martinez 11.00).
# Snai 06/11 10:40: lista 1X2/O-U di 9 partite (Monza-Atalanta assente: resta il dato del 05/11) e
#   8 schede evento. Lulli 9.00 (era 7.50), Pulisic 3.00 (era 2.75).
# Kone M.: ora quotato da entrambi i book (bwin "Kouadio Kone" 5.25, Snai 5.00) ma infortunato per
#   Gazzetta, fantacalcio.it e SosFanta, in dubbio per Sky -> quote NON caricate (override §1).
#   "Ismael Kone" di Roma-Sassuolo e il sassolese, scartato.
# ===== GIORNATA 11 — passata locale 06/11/2026 13:35 =====
# gz.json/fc.json rigenerati (25/25, git diff vuoto: Gazzetta fino 13:21, Lulli 40% e Kone M. fuori confermati).
#   Sincronizzato Bernardeschi fc .90 -> .65: fc.json lo da al 65% gia dalla passata delle 10:10.
# SosFanta riletta 13:37: invariata. Sky aggiornata 06/11 12:34 (articolo ultime news): nessun cambio sui 25.
# bwin 13:39 sulle stesse 7 partite (Inter-Como, Monza-Atalanta, Fiorentina-Juventus ancora assenti):
#   Venezia-Udinese 1X2 2.25/3.30/3.00, Vojvoda marcatore 10.00 e cartellino 5.75, Bernardeschi 3.30 e assist 4.60.
# Snai 13:41: lista di tutte e 10 (Monza-Atalanta di nuovo presente), 8 schede evento:
#   Pulisic 2.75, Colombo L. 4.00, Pellegrino 3.25, Alajbegovic 3.75.
# ===== GIORNATA 11 — passata locale 06/11/2026 14:35 =====
# GAZZETTA aggiornata Genoa-Milan alle 14:31: PAVLOVIC fuori dall'undici e fra gli indisponibili
#   "da valutare" (condizioni non ottimali dopo l'Europa League) -> gz 0.0. fantacalcio.it invariato (titolare).
# SOSFANTA riletta 14:40: Pavlovic 51 / Bartesaghi 49 (era 70). Il resto invariato.
# SKY aggiornata 06/11 14:23: Pavlovic ancora titolare, nessun cambio sui 25.
# bwin 14:40 sulle stesse 7 partite: Pavlovic sempre quotato (11.50, cartellino 3.25); Ramos 2.65,
#   Pulisic 3.10, Politano 4.60, Gallo 18.50; cartellini ritoccati. Snai 14:45: Pulisic 3.00, Colombo L. 4.50.
# PASSATA 15:35: Gazzetta, fantacalcio.it e SosFanta invariati; Sky aggiornata 15:18 senza cambi sui 25
#   (Pavlovic sempre titolare). bwin: Gallo 16.50, cartellino Comuzzo 5.75, assist Politano 4.33 e Ramos 8.50.
#   Snai: Pulisic 2.75; 1X2 Genoa-Milan 4.75 e Inter-Como 3.50 in trasferta; O/U ritoccati.
# PASSATA 17:35: Gazzetta, fantacalcio.it, statistiche, SosFanta e Sky (16:34) invariati sui 25.
#   bwin sulle 7 partite del carosello: 1X2/O-U invariati, Bernardeschi marcatore 3.40 (era 3.30); le altre 3
#   (Fiorentina-Juventus, Inter-Como, Monza-Atalanta) dalla passata parallela delle 17:38.
#   Snai: Kolo Muani 3.00 (era 2.75), Pellegrino 3.50 (era 3.25); 1X2 Fiorentina-Juventus 3.25/3.50/2.05,
#   Parma-Bologna 1.85 in trasferta, O/U Torino-Lecce 1.75/1.95 (gia in dati.json dalla passata delle 17:38).
# PASSATA 18:35: Gazzetta, fantacalcio.it, statistiche e SosFanta invariati; Sky aggiornata 17:47 senza cambi sui 25.
#   bwin su tutte e 10 da bwin_eventi.json: Venezia-Udinese 2.25/3.30/3.00 e O/U 1.77/1.93, assist Politano 4.50,
#   cartellino Pellegrino 4.60; il resto invariato. Snai: Kolo Muani 2.75 (era 3.00); 1X2 Venezia-Udinese 2.30/3.25/3.20
#   e O/U 1.75/1.95, Inter-Como 1.90/4.00/3.60, Fiorentina-Juventus 3.25/3.40/2.10, O/U Roma-Sassuolo 1.30/3.25.
# ===== GIORNATA 12 — passata locale 18/11/2026 ~17:50 (Como-Cagliari sab 21/11 - Monza-Fiorentina lun 23/11) =====
# gz.json/fc.json/statistiche.json rigenerati (25/25). Gazzetta 16/11 10:49 - 18/11 17:36: Bologna-Udinese e
#   Atalanta-Inter oltre le 48h (peso dimezzato). Copiati in P TRANNE Martinez Jo./Provedel di fantacalcio.it:
#   il parser aggancia ancora Lautaro (35%, ballottaggio con Thuram). Pagina letta: Martinez Jo. 80, Provedel 5.
# SOSFANTA lista-formazioni (partite 21-23/11): impaginazione con i blocchi casa/trasferta scambiati, attribuzione
#   verificata per squadra. "In dubbio" senza % -> 0.50 (Chalobah, Pavlovic, Gonzalez N.). "Colombo L." 49% di
#   Monza-Fiorentina e l'omonimo del Monza: Lorenzo Colombo (Genoa) e in panchina al 5%.
# SKY giornata 12, aggiornata 18/11 14:12 (pagina unica). Pavlovic nell'undici ma "in dubbio" -> 0.62;
#   Gudmundsson panchina e in dubbio -> 0.12; Nico Gonzalez non citato -> 0.12; Kalulu indisponibile.
# QUOTE bwin 18/11 17:45 su tutte e 10 le partite: link presi dal sorgente della pagina Serie A (la griglia non si
#   disegna a pannello nascosto, ma gli URL ci sono). Mercati giocatore gia aperti. Snai 18/11 17:55: lista + 10 schede.
# Regola applicata alle quote giocatore: caricate quando le quotano ENTRAMBI i book; se uno dei due lo esclude da tutti
#   i mercati mentre i compagni ci sono, la quota dell'altro non si usa (il floor lo rimetterebbe in campo):
#   Gudmundsson (assente da bwin, Snai 2.25) e Jones C. (assente da bwin, Snai 5.00).
#   Kalulu: Snai 16.00 non usata, indisponibile per tutte e quattro le fonti (override §1).
# Omonimi scartati: Ismael Kone (Sassuolo), Leonardo Colombo (Monza), Lautaro Martinez (Inter).
# ===== GIORNATA 12 — passata locale 19/11/2026 09:55 =====
# gz.json/fc.json/statistiche.json rigenerati (25/25): Gazzetta invariata sui 25 (Colombo ora oltre le 48h -> stale);
#   fantacalcio.it Gudmundsson A. 12% (in panchina, era in dubbio 50%). Martinez Jo. resta 80 (parser ancora su Lautaro 35%).
# SOSFANTA riletta 19/11 ~10:00: invariata sui 25. SKY aggiornata 19/11 09:51: DOEKHI ora nell'undici (era panchina) -> .90;
#   resto invariato (Pavlovic nell'undici ma in dubbio .62, Gudmundsson panchina e in dubbio, Kalulu indisponibile).
# bwin 19/11 ~10:00 su tutte e 10 (bwin_eventi.json): 1X2/O-U invariati. Lulli 8.25 (era 7.00), Pulisic 2.50, Woltemade 2.35,
#   Bernardeschi 3.10, Vojvoda 11.50; assist e cartellini ritoccati. Snai 19/11 ~10:05: 1X2 Como-Cagliari 1.28/5.50/9.00,
#   Lazio-Lecce 1.33/5.00/8.50, Bologna-Udinese 1.70/3.75/4.75; marcatori invariati tranne Gallo 16.00 (era 33.00).
# ===== GIORNATA 12 — passata locale 19/11/2026 18:16 =====
# GAZZETTA aggiornata oggi 17:35-18:08 su Lazio-Lecce, Como-Cagliari, Parma-Roma, Napoli-Torino, Sassuolo-Genoa, Milan
#   (15:25): PAVLOVIC ora ballottaggio Diawara-Pavlovic 60-40 (era indisponibile) e "convocabile"; Colombo panchina, non
#   piu stale. Bologna-Udinese e Atalanta-Inter/Monza-Fiorentina ancora del 16/11 (peso dimezzato).
# FANTACALCIO.IT: Lulli 45% (era 40), Nico Gonzalez ora indisponibile (era panchina .12). Martinez Jo. resta 80 (parser su Lautaro).
# SOSFANTA 19/11 ~18:20: Pavlovic titolare 51% (era in dubbio), Doekhi 45% (era 40). Resto invariato.
# SKY aggiornata 19/11 16:32: invariata sui 25.
# bwin 19/11 ~18:25 su tutte e 10: 1X2/O-U invariati. Woltemade 2.37, Kolo Muani 2.60, Ramos 2.15, Gonzalez 3.20, Bernardeschi 3.20,
#   Doekhi 8.00, Lulli 7.25, Pavlovic 11.50, Vojvoda 12.00; cartellini ritoccati. Snai ~18:30: 1X2 Como-Cagliari 1.28/5.75/10,
#   Lazio-Lecce 9.00 trasferta, Parma-Roma 1.28, Bologna X 3.60, Sassuolo-Genoa 2.75/3.25/2.45; marcatori Pulisic 2.00, Politano 3.00;
#   Kalulu non piu quotato da Snai.
# ===== GIORNATA 12 — passata locale 20/11/2026 ~09:45 =====
# GAZZETTA: Milan aggiornata 19/11 18:59 -> ballottaggio PULISIC-Cisse 70-30 (era titolare .90); Diawara-Pavlovic resta 60-40.
#   Monza-Fiorentina aggiornata 19/11 19:24 (Pellegrino non piu stale). Bologna-Udinese e Atalanta-Inter ancora del 16/11.
# FANTACALCIO.IT invariato sui 25 (Martinez Jo. resta 80: il parser aggancia ancora Lautaro 35%).
# SOSFANTA 20/11 ~09:30: Doekhi 51% (era 45, ballottaggio con Provstgaard). Resto invariato.
# SKY: l'hub non ha piu la pagina unica; letti i 10 widget /partite/2026/giornata-12/<casa>-<trasferta>/formazioni dall'HTML
#   (il widget non si disegna a pannello nascosto, ma i dati sono nel sorgente). PAVLOVIC fuori dall'undici (Diawara titolare),
#   "in dubbio" e anche in indisponibili -> .12 (era .62). Resto invariato (Thuram-Esposito, Lautaro panchina in dubbio).
# bwin 20/11 ~09:35 su tutte e 10: 1X2/O-U invariati. Doekhi 7.50, Politano 4.10, Thuram 1.93; cartellini Martinez Jo. 9.25,
#   Skorupski 9.00, Comuzzo 5.00, Pavlovic 4.20, Pellegrino 4.80; assist ritoccati. Snai ~09:40: marcatori invariati;
#   1X2 Como-Cagliari 1.30/5.75/9.00, Lazio-Lecce 1.38/4.75/8.50 (O/U 1.50/2.40), Atalanta-Inter 4.75/4.50/1.57.
# ===== GIORNATA 12 — passata locale 20/11/2026 ~13:35 =====
# GAZZETTA aggiornata su tutte e 10 le partite (20/11 01:39-13:15): nessuna piu oltre le 48h (stale azzerato ovunque).
#   ALAJBEGOVIC ora in panchina, ballottaggio Conceicao-Alajbegovic 60-40 -> .40 (era titolare .90). Nico Gonzalez
#   "ancora fuori", rientro alla 13a. Sucic-Jones 60-40 confermato.
# FANTACALCIO.IT copiato da fc.json: JONES C. ora in panchina (.12, era ballottaggio 55%). Martinez Jo. 80 / Provedel 5
#   letti in pagina (Inter 10:17): il parser aggancia ancora Lautaro (35%) e da a Provedel la panchina generica .12.
# SOSFANTA 20/11 ~13:45: PAVLOVIC 30% (ballottaggio Diawara 70, era 51), Doekhi 49% (Provstgaard 51, era 51),
#   NICO GONZALEZ ora fra gli indisponibili (era in dubbio .50). Resto invariato.
# SKY (widget per partita letti dal sorgente) invariata sui 25.
# NICO GONZALEZ: indisponibile per Gazzetta, fantacalcio.it e SosFanta, non citato da Sky -> override §1 come per Kone M.
#   in G11: quote bwin 3.20 / Snai 2.75 NON caricate, altrimenti il floor lo rimetterebbe in campo.
# bwin 20/11 ~13:50 su tutte e 10 (bwin_eventi.json): 1X2/O-U invariati. Lulli 8.25 (era 7.25), Politano 3.90 (era 4.10);
#   assist Gonzalez 3.90, Kolo Muani 4.75, Colombo 6.75; cartellini Pavlovic 3.80, Gallo 4.80, Alajbegovic 7.25,
#   Woltemade 7.75, Kolo Muani 7.00, Colombo 5.25. Snai ~13:55: marcatori invariati; 1X2 Como-Cagliari 1.28/6.00/10.00
#   (O/U 1.47/2.50), Juventus-Venezia 1.36/5.25/8.00, Sassuolo-Genoa 2.50 trasferta, Milan-Frosinone 5.50, Atalanta-Inter 5.00/4.50/1.55.
# ===== GIORNATA 12 — passata locale 20/11/2026 14:35 =====
# Gazzetta, fantacalcio.it, statistiche (gz/fc/statistiche.json rigenerati, git diff vuoto) e SosFanta invariati sui 25.
# SKY non riletta: a pannello nascosto il widget formazioni non si carica (banner consenso); valori della lettura ~13:45.
# bwin ~14:40 su tutte e 10: 1X2/O-U, marcatori e assist invariati; cartellino Ramos 5.00 (era 5.50).
# Snai ~14:50: marcatori invariati; 1X2 Como-Cagliari 1.30/5.75/9.00 (O/U 1.50/2.40), Lazio-Lecce 8.00 trasferta,
#   Atalanta-Inter 4.75/4.50/1.57.
# ===== GIORNATA 12 — passata locale 20/11/2026 15:35 =====
# Gazzetta e statistiche invariate sui 25 (Gazzetta Como-Cagliari 15:20, Sassuolo-Genoa 14:55: nessun cambio sui nostri).
# FANTACALCIO.IT copiato da fc.json: PAVLOVIC ballottaggio 55% (era titolare), JONES C. ballottaggio 45% (era panchina),
#   CHALOBAH in panchina (era in dubbio .50). Martinez Jo./Provedel restano 80/5 (parser aggancia ancora Lautaro).
# SOSFANTA ~15:40: CHALOBAH ballottaggio Kempf-Chalobah 55-45 (era in dubbio). Resto invariato.
# SKY (widget per partita, sorgente) invariata sui 25.
# bwin ~15:45 su tutte e 10: 1X2 Como-Cagliari 8.50 trasferta, Lazio-Lecce 1.38/5.00/7.25, Napoli-Torino 1.49/4.40/6.00,
#   Juventus-Venezia 1.35/5.00/7.75, Bologna-Udinese 1.72/3.70/4.60, Sassuolo-Genoa 2.70 casa, Milan-Frosinone 1.53 (O/U 1.34/2.95),
#   Atalanta-Inter 4.40/4.40/1.61; O/U Parma-Roma 1.53/2.30. Marcatori Comuzzo 18.50, Pavlovic 11.00, Alajbegovic 2.95,
#   Politano 3.80, Colombo 2.80, Thuram 1.95; assist e cartellini ritoccati. Snai ~15:55: marcatori invariati,
#   1X2 Atalanta-Inter 5.00/4.50/1.55.
# ===== GIORNATA 12 — passata locale 20/11/2026 16:35 =====
# NB: gz.json/fc.json NON sono tracciati da git: il "git diff vuoto" delle passate precedenti non provava nulla.
# GAZZETTA: Bologna-Udinese aggiornata 16:30 (Skorupski, Vojvoda, Bernardeschi titolari, invariati). Resto invariato.
# FANTACALCIO.IT copiato da fc.json: ALAJBEGOVIC 60% (era 40), BERNARDESCHI 45% (era 60). Martinez Jo./Provedel
#   restano 80/5 (il parser aggancia ancora Lautaro: 35%).
# SOSFANTA ~16:40 invariata sui 25 (Colombo L. nei ballottaggi e' l'omonimo del Monza).
# SKY: articolo "probabili formazioni giornata 12" del 20/11 coerente con i valori in P; Pavlovic ora anche
#   nell'elenco indisponibili ("ad oggi e' piu no che si"): tenuto .12 (in dubbio), come dai widget per partita.
# bwin ~16:45 su tutte e 10: 1X2 Lazio-Lecce trasferta 7.00 (era 7.25); marcatori Lulli 7.25 (era 8.25), Gallo 17.00
#   (era 19.50); assist Doekhi 13.00, Bernardeschi 4.50; cartellino Kone 4.80. Resto invariato.
# Snai ~16:55: 1X2/O-U invariati su tutte e 10; marcatori Juventus-Venezia e Milan-Frosinone invariati; scheda
#   Parma-Roma non caricata a pannello nascosto (Lulli 9.00 / Kone 6.00 della passata 15:55); altre non rilette.
# ===== GIORNATA 12 — passata locale 20/11/2026 18:35 =====
# GAZZETTA (17:40-18:17), FANTACALCIO.IT e statistiche: valori invariati sui 25 (confronto gz.json/fc.json vs P).
# SOSFANTA ~18:40 invariata sui 25. SKY articolo G12 aggiornato 17:59: coerente con P (Pavlovic fra gli indisponibili, tenuto .12).
# bwin ~18:45 su tutte e 10: 1X2 Como-Cagliari 1.30/5.50/8.75, Juventus-Venezia 1.35/5.25/7.50, Sassuolo-Genoa
#   2.65/3.30/2.50 (O/U 1.85/1.83); marcatori Gallo 19.50 (era 17.00), Colombo 2.85 (era 2.80); cartellini ritoccati
#   (Skorupski 12.00, Chalobah 7.50, Ramos 5.50, Colombo 5.50, Pulisic 6.25, Pavlovic 4.10, ...).
# Snai ~18:50: 1X2 Como-Cagliari 1.28/5.75/10.00, Parma-Roma 11.00/5.75/1.28; marcatori invariati su tutte e 10 le schede.
# ===== GIORNATA 13 — prima passata locale 27/11/2026 ~10:00 =====
# GAZZETTA (26/11 18:31 - 27/11 01:37, nessuna stale), FANTACALCIO.IT e statistiche da gz/fc/statistiche.json (25/25).
# SOSFANTA (lista-formazioni, G13 con Venezia-Bologna 27/11) e SKY (pagina probabili G13, aggiornata 27/11 09:54) letti col browser.
# GAZZETTA mette PROVEDEL titolare e Martinez Jo. in panchina (le altre tre fonti il contrario). Thuram 40% per Gazzetta.
# SKY: Pavlovic titolare ma "in dubbio" -> .62 (favorito, non .90). Nico Gonzalez fra le riserve e in dubbio -> .12.
# COLOMBO: indisponibile per tutte e quattro (SosFanta: crociato, stagione finita); assente dai mercati di entrambi i book.
# KALULU: indisponibile per tutte e quattro; bwin lo quota ancora (17.00) ma Snai no: quote non caricate (override §1).
# NICO GONZALEZ: indisponibile per Gazzetta e SosFanta, in dubbio per fantacalcio.it e Sky; assente da bwin, Snai 4.50 non usata.
# bwin ~10:10 su tutte e 10 (bwin_eventi.json aggiornato a G13), mercati giocatore aperti. Snai ~10:25: lista 10/10, schede 9/9.
# ===== GIORNATA 13 — passata locale 27/11/2026 13:35 =====
# GAZZETTA (timestamp 26/11 23:34 - 27/11 12:58): valori invariati sui 25. FANTACALCIO.IT copiato da fc.json:
#   DOEKHI 45% (era 60), VOJVODA 40% (era 45), RAMOS 60% (era titolare).
# SOSFANTA ~13:40: PROVEDEL 55% titolare, MARTINEZ JO. 45% (si e invertito il ballottaggio). Resto invariato.
# SKY (pagina probabili G13 aggiornata 27/11 13:36): PROVEDEL titolare e Martinez Jo. fra le riserve; THURAM fra le
#   riserve (Esposito-Lautaro titolari); BERNARDESCHI fra le riserve (Alhassane titolare). Pavlovic sempre titolare in dubbio.
# bwin ~13:45 su tutte e 10: 1X2/O-U invariati. Vojvoda 6.25 (era 7.25), Chalobah 11.00, Kolo Muani 3.75; assist Lulli 3.10,
#   Politano 3.30, Pulisic 4.00, Kolo Muani 7.50; cartellini Skorupski 9.00, Pavlovic 4.20, Ramos 5.25, Chalobah 5.00,
#   Vojvoda 6.25. Il cartellino del portiere Inter resta quotato su Josep Martinez (11.00), non su Provedel.
# Snai ~13:55: lista 10/10 (Venezia-Bologna 3.00/3.10/2.50, Udinese-Fiorentina 2.25 trasferta, Como-Juventus 1.95/3.40/3.75,
#   Lecce-Atalanta 4.00/3.75/1.80); schede 9/9: Comuzzo 33.00, Woltemade 4.00, Kolo Muani 3.75, resto invariato.
# ===== GIORNATA 13 — passata locale 27/11/2026 14:35 =====
# GAZZETTA invariata sui 25. FANTACALCIO.IT ricopiato da fc.json (alla 13:35 tre valori non erano stati copiati):
#   PAVLOVIC titolare (era 55), POLITANO 55% (era 60), THURAM 40% (era 65); KALULU 55% in ballottaggio con Celik.
# SOSFANTA ~14:40: KALULU di nuovo disponibile (Celik-Kalulu 60-40), NICO GONZALEZ passa da indisponibile a "in dubbio"
#   (fuori dagli 11 -> .12). Resto invariato (Provedel 55 / Martinez 45).
# SKY (pagina G13 aggiornata 27/11 14:37): invariata sui 25; Kalulu fra gli indisponibili, Nico Gonzalez in dubbio.
# KALULU: override §1 tolto (fc.it e SosFanta lo danno disponibile), restano 0 Gazzetta e Sky; quote non caricate
#   perche Snai continua a non quotarlo (bwin 17.00).
# bwin ~14:45 su tutte e 10: 1X2 ritoccati su 9 partite; GUDMUNDSSON 4.75 (era 3.80), Bernardeschi 3.80, Comuzzo 16.50,
#   Doekhi 12.00, Ramos 2.40, Kolo Muani 3.80; cartellini ritoccati (Martinez Jo. 12.00, Pavlovic 4.33, Thuram 6.25...).
# Snai ~14:55: lista 10/10 (Torino-Lazio, Inter-Genoa, Udinese-Fiorentina, Sassuolo-Napoli, Cagliari-Milan ritoccate);
#   schede 9/9: POLITANO 3.00 (era 3.25), resto invariato.
# ===== GIORNATA 13 — passata locale 27/11/2026 15:35 =====
# GAZZETTA e FANTACALCIO.IT invariati sui 25; ricopiato fc.json: VOJVODA 45% (in P era rimasto 40).
# SOSFANTA ~15:40 invariata sui 25.
# SKY (pagina G13 aggiornata 27/11 15:36): KALULU passa da indisponibile a riserva (.12); resto invariato.
# bwin ~15:45 su tutte e 10: 1X2/O-U invariati. BERNARDESCHI 4.00 (era 3.80), JONES 5.50 (era 5.75);
#   assist Pulisic 3.90, Thuram 4.10; cartellini Martinez Jo. 13.00, Comuzzo 5.00, Doekhi 5.50, Pellegrino 4.60, Politano 6.00.
# Snai ~15:55: lista Venezia-Bologna 3.10/3.10/2.45 (O/U 2.00/1.72), Torino-Lazio 3.40/3.25/2.15, Sassuolo-Napoli X 4.25,
#   Roma-Monza 2 a 13.00; schede 9/9: CHALOBAH 9.00 (era 12.00), resto invariato.
# ===== GIORNATA 13 — passata locale 27/11/2026 16:35 =====
# GAZZETTA (Sassuolo-Napoli aggiornata 16:07) e FANTACALCIO.IT: valori invariati sui 25 (confronto gz/fc.json vs P).
# SOSFANTA ~16:40 invariata sui 25. SKY (pagina G13 aggiornata 27/11 16:50) invariata sui 25.
# bwin ~16:45 su tutte e 10: 1X2/O-U invariati. GUDMUNDSSON SPARITO da tutti i mercati di Torino-Lazio (marcatore,
#   assist, cartellino) mentre i compagni ci sono; Snai lo quota ancora 3.25 ma, come da regola G12, quota non usata.
#   Bernardeschi 3.70 (era 4.00), JONES 4.33 (era 5.50), Kone 5.25, Chalobah 12.50, Kalulu 20.00; assist Jones 4.40,
#   Thuram 4.20, Pulisic 4.00, Kone 5.25, Gallo 6.50; cartellini Skorupski 9.75, Bernardeschi 4.33, Pavlovic 4.20,
#   Jones 6.50, Thuram 6.00.
# Snai ~16:55: lista 10/10 invariata; schede 9/9: POLITANO 2.75 (era 3.00), GALLO 25.00 (era 12.00), resto invariato.
# ===== GIORNATA 13 — passata locale 27/11/2026 17:57 =====
# GAZZETTA (Inter-Genoa 17:44, Como-Juventus 16:58) e FANTACALCIO.IT: confronto gz/fc.json vs P -> KALULU per Gazzetta
#   passa da indisponibile a panchina (.12). Resto invariato.
# SOSFANTA ~18:00 invariata sui 25. SKY (pagina G13 aggiornata 27/11 17:57): ALAJBEGOVIC titolare (Conceicao fra le
#   riserve), prima era fra le riserve; resto invariato.
# bwin ~18:05 su tutte e 10: Venezia-Bologna 2.85/3.20/2.45 (O/U 2.00/1.71), Roma-Monza 2 a 10.00, Cagliari-Milan
#   4.60/3.70/1.71 (O/U 1.80/1.90). PULISIC 3.00 (era 2.95); assist Ramos 7.00, Pavlovic 13.50, Kone 5.50; cartellini
#   Skorupski 9.50, Chalobah 6.25, Gallo 5.50, Pellegrino 5.00, Kolo Muani 5.25. Gudmundsson sempre assente.
# Snai ~18:10: lista Venezia-Bologna 3.10/3.10/2.40, Torino-Lazio 3.40/3.25/2.20, Udinese-Fiorentina 3.10/3.40/2.25,
#   Cagliari-Milan O/U 1.85/1.85; schede 9/9 invariate. KALULU ora quotato anche da Snai (33.00): presente in entrambi i
#   book, quote caricate (bwin 21.00 / assist 16.00 / cartellino 4.60).
# ===== GIORNATA 13 — passata locale 27/11/2026 18:35 (chiusa alle 21:15: browser bloccato ~2h) =====
# GAZZETTA (Cagliari-Milan aggiornata 18:08): PAVLOVIC in panchina (.12, "piu facile che venga lasciato a riposo").
#   FANTACALCIO.IT invariato sui 25 (confronto fc.json vs P).
# SOSFANTA ~18:40: Venezia-Bologna al 100% (SKORUPSKI e BERNARDESCHI 1.00), THURAM 51% (era 49). Resto invariato.
# SKY non riletta: il navigate e andato in timeout due volte; restano i valori della passata 17:57 (stesso turno).
# bwin ~21:05 su 9/10: Venezia-Bologna gia in corso (quote live, non usate: restano quelle delle 18:05).
#   Udinese-Fiorentina O/U 1.65/2.10, Roma-Monza 2 a 9.75. JONES 4.40, KONE 5.50, KOLO MUANI 3.50 (era 3.80),
#   KALULU 20.00, RAMOS 2.45, PAVLOVIC 13.50; assist Pellegrino 6.75, Pulisic 4.10, Kalulu 15.50, Pavlovic 14.00;
#   cartellini Jones 6.25, Thuram 5.75, Comuzzo 4.80, Kalulu 5.00. Gudmundsson e Nico Gonzalez sempre assenti.
# Snai ~21:15: lista Sassuolo-Napoli 4.75/4.00/1.67, Roma-Monza 1.20/7.50/11.00, Como-Juventus X 3.50; schede
#   marcatori NON rilette (ora tarda, browser instabile): restano quelle delle 18:10.
# ===== GIORNATA 14 — prima passata locale 02/12/2026 17:11 =====
# Repo trovato con un rebase G13 rimasto a meta (conflitti su docs/index.html e report G13): risolto tenendo la
#   versione della passata locale 27/11 21:08 e completato prima del pull.
# GAZZETTA (30/11 19:22 - 02/12 09:34, nessuna oltre le 48h), FANTACALCIO.IT e statistiche: 25/25 da gz/fc/statistiche.json.
# SOSFANTA (lista-formazioni, G14 verificata: BOL-ROM 04/12) letta col browser. MARTINEZ JO. (contusione alla coscia) e
#   PAVLOVIC (coliche renali) fra gli INDISPONIBILI "in dubbio per la 14a" -> 0.0; Kolo Muani e Colombo indisponibili.
# SKY: la pagina probabili dice "non ancora disponibili" e il link squadra per squadra e ancora della G13 -> None.
# bwin 10/10 (bwin_eventi.json aggiornato a G14), mercati giocatore gia aperti. Assenti da tutti i mercati: Martinez Jo.
#   (il cartellino del portiere Inter e su Provedel, 13.50), Pavlovic, Nico Gonzalez, Kolo Muani, Colombo (il "Leonardo
#   Colombo" di Monza-Como e un omonimo del Monza). GUDMUNDSSON torna quotato (3.20, Snai 2.75) pur in panchina per tre fonti.
# Snai lista 10/10, schede 9/9. PAVLOVIC quotato solo da Snai (16.00): quota caricata, bwin a None. NICO GONZALEZ Snai 3.00
#   non usata (indisponibile per Gazzetta, 5% SosFanta, assente da bwin).
# ===== GIORNATA 14 — passata locale 04/12/2026 ~09:45 =====
# GAZZETTA (03/12 18:18 - 04/12 00:34, nessuna stale) 24/25: Gudmundsson non agganciato dal parser (nome a capo nella
#   panchina della Lazio) -> letto in pagina: panchina .12. KONE M. ora ballottaggio 30% (De Roon), PAVLOVIC in panchina,
#   DOEKHI 40% (Leite), JONES 60%, VOJVODA 45%, ALAJBEGOVIC 70%, BERNARDESCHI 55%, KALULU e LULLI titolari.
# FANTACALCIO.IT copiato da fc.json (25/25): Martinez Jo. 50 (in dubbio), Kalulu 60, Thuram 45, Kone M. panchina.
# SOSFANTA (G14, BOL-ROM 04/12) letta col browser: Martinez Jo. 5%, Kone M. 60, Lulli 51, Thuram 95, Pavlovic 45 (Diawara).
# SKY ora sulla G14 (aggiornata 04/12 09:33, pagina unica, nessun ballottaggio): titolare .90, riserva .12.
#   Kolo Muani SQUALIFICATO per Sky (indisponibile per le altre). Pavlovic, Doekhi, Kone, Lulli, Bernardeschi titolari.
# bwin 10/10 da bwin_eventi.json (~09:50). PAVLOVIC torna quotato (9.50) -> entrambi i book, quote caricate.
#   GUDMUNDSSON sparito da tutti i mercati di Lazio-Atalanta (Doekhi c'e): Snai 2.75 NON usata (regola G12).
#   Il cartellino del portiere Inter torna anche su Josep Martinez (9.50; Provedel 11.00).
# Snai lista 10/10, schede 9/9. NICO GONZALEZ Snai 3.00 non usata (panchina per tutte e quattro, assente da bwin).
# Omonimi scartati: Lautaro Martinez (Inter), Leonardo Colombo (Monza).
# ===== GIORNATA 14 — passata locale 04/12/2026 13:36 =====
# GAZZETTA (03/12 18:18 - 04/12 11:03, nessuna stale) 25/25 da gz.json: valori invariati, Gudmundsson ora agganciato.
# FANTACALCIO.IT da fc.json: VOJVODA 40 (era 55), POLITANO 65 (era titolare), BERNARDESCHI 45 (era 40).
# SOSFANTA (G14, BOL-ROM 04/12): VOJVODA 55 (era 95), POLITANO 70 (Neres), KONE M. 49, LULLI 49, JONES 49.
# SKY (aggiornata 04/12 13:36): Roma con Balerdi e De Roon -> LULLI e KONE M. fra le riserve (.12). Resto invariato.
# bwin 10/10 ~13:45: O/U Bologna-Roma 1.78/1.90, Venezia-Sassuolo 1.71/2.00; cartellini Skorupski 9.25, Comuzzo 4.80;
#   assist Doekhi 14.50. Gudmundsson, Nico Gonzalez, Kolo Muani sempre assenti.
# Snai lista: Bologna-Roma 4.75/3.60/1.75 (O/U 1.75/1.95), Napoli-Lecce 1.33/5.25/8.50, Venezia-Sassuolo 2.15/3.25/3.25.
#   Schede marcatori 9/9 invariate.
# ===== GIORNATA 14 — passata locale 04/12/2026 14:36 =====
# GAZZETTA (Frosinone-Inter 14:30, Napoli-Lecce 14:13, Bologna-Roma 13:40) e FANTACALCIO.IT: gz/fc.json = P su tutti e 25.
# SOSFANTA (G14, BOL-ROM 04/12) invariata sui 25.
# SKY (aggiornata 04/12 14:24): Bisseck, Bastoni, Calhanoglu out per l'Inter; "possibile giro di riposo per PULISIC"
#   (toccherebbe a Cissè) pur restando nell'XI -> Pulisic da .90 a .62 (favorito nel ballottaggio). Resto invariato.
# bwin 10/10 ~14:50: Frosinone-Inter 5.00/4.80/1.51 (O/U 1.25/3.60), Monza-Como 6.25/4.80/1.42, Lazio-Atalanta
#   1.93/3.80/3.30, Juventus-Udinese 1.43/4.50/6.75, Venezia-Sassuolo 2 a 3.10. WOLTEMADE 2.25 (era 2.45), Jones 4.60,
#   Alajbegovic 3.10, Politano 3.10, Vojvoda 9.50; cartellini Thuram 5.00, Woltemade 5.50, Ramos 5.50, Pellegrino 5.00.
#   Gudmundsson, Nico Gonzalez, Kolo Muani sempre assenti.
# Snai lista: Napoli-Lecce X 5.00, Lazio-Atalanta 2 a 3.50. Schede marcatori 9/9 invariate.
# ===== GIORNATA 14 — passata locale 04/12/2026 21:04 (Bologna-Roma in corso dalle 20:45) =====
# GAZZETTA: Bologna-Roma tolta dalla pagina (partita iniziata) -> 21/25, per Skorupski/Lulli/Kone M./Bernardeschi
#   restano i valori Gazzetta delle 13:40. Juventus-Udinese aggiornata 17:20: ALAJBEGOVIC titolare (.90, era 70%).
# FANTACALCIO.IT e SOSFANTA su Bologna-Roma riportano le formazioni ufficiali: LULLI, KONE M., BERNARDESCHI in
#   panchina (fc .12, SosFanta 5%), SKORUPSKI titolare (SosFanta 100%). Resto invariato. Sky non riletta.
# bwin 9/10 (Bologna-Roma live: quote pre-partita invariate). Genoa-Torino 1 a 2.25; Thuram 1.85, Pellegrino 2.35;
#   cartellini allungati quasi ovunque (Pulisic 7.75, Kalulu 7.00, Woltemade 6.50). Gudmundsson sempre quotato (3.30).
# Snai lista 8/8 (Monza-Como 7.00/4.75/1.44, Napoli-Lecce 1.36/5.25/8.50, Juve-Udinese 2 a 7.50, Milan-Parma 2 a 13.00,
#   Venezia-Sassuolo O/U 1.75/1.95; Frosinone-Inter non letta dalla lista, tenuta). Schede marcatori 8/8 invariate.
# ===== GIORNATA 15 — prima passata locale 11/12/2026 09:31 =====
# GAZZETTA (09/12 11:47 - 10/12 23:54, nessuna stale) 25/25 da gz.json; FANTACALCIO.IT 25/25 da fc.json; statistiche 25/25.
# SOSFANTA (G15, lista-formazioni): Martinez Jo. 51 / Provedel 49, Doekhi 55, Pavlovic 49, Chalobah 55, Alajbegovic 60,
#   Jones 49, Nico Gonzalez 40 (con Conceicao), Politano 49 (con Favasuli), Bernardeschi 45 (con Orsolini).
# SKY (G15, aggiornata 11/12 09:24): Martinez Jo. titolare, Provedel/Doekhi/Pavlovic/Jones/Gudmundsson/Bernardeschi/
#   Nico Gonzalez in panchina; Thuram indisponibile (attesa esami), Kolo Muani squalificato.
# bwin 10/10 (bwin_eventi.json aggiornato a G15), mercati giocatore aperti. Gudmundsson assente dai mercati di Lazio-Roma:
#   Snai 3.50 NON usata (regola G12). Nico Gonzalez quotato da entrambi (bwin 3.20 / Snai 2.75) pur in panchina per 3 fonti.
#   Thuram e Kolo Muani assenti da entrambi. Omonimi scartati: Lautaro Martinez (Inter), Leonardo Colombo (Monza).
# Snai lista 9/10 (Lazio-Roma dalla scheda evento: 3.60/3.50/2.00, O/U 1.57/2.25); marcatori 8/8.
# ===== GIORNATA 15 — passata locale 11/12/2026 13:36 =====
# GAZZETTA (11/12 10:33 - 13:14) 23/25 da gz.json + 2 letti in pagina: JONES ("21 Jones" fra le riserve Inter) e
#   NICO GONZALEZ ("31 Nico" fra le riserve Juve) in panchina (.12). Cambi: MARTINEZ JO. titolare (.90, era panchina),
#   PROVEDEL in panchina (.12), JONES in panchina (era titolare), VOJVODA in panchina (.12, era titolare).
# FANTACALCIO.IT da fc.json: VOJVODA 55 (era 60). Resto invariato.
# SOSFANTA (G15): MARTINEZ JO. 95 (era 51), PROVEDEL 5 (era 49), PAVLOVIC 95 (era 49), POLITANO 51 (era 49).
# SKY (G15, aggiornata 11/12 13:24): ribalta il portiere Inter -> PROVEDEL titolare, MARTINEZ JO. in panchina;
#   JONES titolare (era panchina). Pavlovic, Doekhi, Gudmundsson, Bernardeschi, Nico Gonzalez in panchina.
# bwin 10/10 ~13:45: Como 1.60, Lazio-Roma 3.30/3.50/2.05, Inter-Torino 2 a 8.75 (U 2.87), Napoli-Milan O 1.75,
#   Juventus-Monza 1.42/4.60/6.75, Cagliari-Venezia U 1.73. Vojvoda 7.00, Doekhi 13.50, Pulisic 3.90, Bernardeschi 5.00;
#   cartellini Kone 2.45, Lulli 2.87, Doekhi 3.20, Pavlovic 3.60, Bernardeschi 3.80, Pellegrino 4.33, Ramos 4.60,
#   Skorupski 8.25. Gudmundsson sempre assente; Thuram e Kolo Muani assenti.
# Snai lista 9/10 (Napoli 2.25, Lecce-Sassuolo 2 a 2.60; Lazio-Roma dalla scheda 3.60/3.50/1.95); marcatori 8/8,
#   NICO GONZALEZ 3.00 (era 2.75).
# ===== GIORNATA 15 — passata locale 11/12/2026 14:32 =====
# GAZZETTA 23/25 (Inter-Torino ora 13:38), invariata: Jones e Nico Gonzalez ancora fra le riserve (letti in pagina).
# FANTACALCIO.IT invariata; THURAM ora "in dubbio" 50% (era 0). SOSFANTA invariata salvo THURAM "in dubbio" (fuori dagli 11).
# SKY (aggiornata 11/12 14:32) ribalta di nuovo il portiere Inter: MARTINEZ JO. titolare, PROVEDEL fuori;
#   JONES fuori (Barella-Stankovic-Sucic). Resto come alle 13:24.
# bwin 10/10 ~14:45: 1X2 e O/U invariati. Bernardeschi 5.25; cartellini Martinez Jo. 14.50, Provedel 17.00,
#   Comuzzo 4.75, Lulli 3.10, Jones 7.25, Pellegrino 4.50, Ramos 5.00, Politano 5.50, Pulisic 5.75. Gudmundsson,
#   Thuram, Kolo Muani sempre assenti.
# Snai lista 9/10 (Udinese 3.10, era 3.00) + Lazio-Roma dalla scheda 3.60/3.50/1.95 invariata; marcatori 8/8 invariati.
# ===== GIORNATA 15 — passata locale 11/12/2026 15:36 =====
# GAZZETTA 23/25, FANTACALCIO.IT e statistiche invariati (git diff vuoto; P già allineata). SOSFANTA invariata.
# SKY (aggiornata 11/12 15:36) invariata sui 25: Martinez Jo. titolare, Jones fuori, Thuram indisponibile.
# bwin 10/10 ~15:45: Udinese-Frosinone X 3.50 (era 3.60), O/U 1.57/2.25 (era 1.52/2.35); resto 1X2/O-U invariato.
#   Bernardeschi 4.40 (era 5.25), Jones 5.50, Pulisic 3.80, Pellegrino 2.20, assist Alajbegovic 3.90;
#   cartellini Kone 2.30, Lulli 2.95, Doekhi 3.00, Comuzzo 4.60, Jones 7.50, Ramos 5.25, Martinez Jo. 15.00.
#   Gudmundsson, Thuram, Kolo Muani sempre assenti.
# Snai lista 9/10: Cagliari 2.70/3.10, Lecce 2.70, Inter-Torino 1.25/6.50/11.00, Atalanta-Genoa 2 a 3.75 (O/U 1.65/2.10);
#   Lazio-Roma dalla scheda 3.60/3.50/2.00 (era 1.95). Marcatori 8/8 invariati.
# ===== GIORNATA 15 — passata locale 11/12/2026 16:36 =====
# GAZZETTA 23/25, FANTACALCIO.IT e statistiche invariati (git diff vuoto, P allineata). SOSFANTA invariata.
# SKY (aggiornata 11/12 16:36) invariata sui 25.
# bwin 10/10 ~16:45: 1X2 e O/U invariati. VOJVODA 6.50 (era 7.00); cartellino Alajbegovic 6.00 (era 5.25). Resto
#   invariato. Gudmundsson, Thuram, Kolo Muani sempre assenti.
# Snai lista 9/10: Udinese 3.00 (era 3.10); Lazio-Roma dalla scheda 3.60/3.50/2.00 invariata. Marcatori 8/8 invariati.
# ===== GIORNATA 15 — passata locale 11/12/2026 17:44 =====
# GAZZETTA 23/25, FANTACALCIO.IT e statistiche invariati (git diff vuoto, P allineata). SOSFANTA invariata.
# SKY hub invariato sui 25.
# bwin 10/10 ~17:35: Udinese 2.95 (era 2.90); resto 1X2/O-U invariato. WOLTEMADE 2.05 (era 2.35), Vojvoda 7.00
#   (era 6.50), Pellegrino 2.25; assist Alajbegovic 3.80, Nico Gonzalez 4.40; cartellini Martinez Jo. 14.50,
#   Bernardeschi 3.90, Ramos 5.00, Woltemade 6.25, Nico Gonzalez 5.50. Gudmundsson, Thuram, Kolo Muani sempre assenti.
# Snai lista 9/10: Cagliari-Venezia 2.90/3.10/2.50, Parma-Fiorentina 6.00/4.00/1.52, Napoli 2.30; Lazio-Roma dalla
#   scheda 3.60/3.50/2.00 invariata. Marcatori 8/8 invariati.
# ===== GIORNATA 16 — prima passata locale 18/12/2026 ~13:45 (Frosinone-Lazio ven 18/12 18:30 - Atalanta-Napoli dom 20/12 20:45) =====
# GAZZETTA (17/12 19:49-22:05, nessuna stale) 24/25 da gz.json + NICO GONZALEZ letto in pagina: panchina Juve con
#   ballottaggio Conceicao-Nico 70-30 -> .30. Inter: Provedel-Martinez 55-45. Alajbegovic in panchina, Comuzzo indisponibile.
# FANTACALCIO.IT da fc.json TRANNE il portiere Inter (il parser aggancia ancora Lautaro): pagina letta, PROVEDEL titolare (.90),
#   MARTINEZ JO. fra le riserve (.12). Jones 40, Thuram 40, Nico Gonzalez 40, Bernardeschi 40, Vojvoda 60, Chalobah 60.
# SOSFANTA (lista-formazioni G16, partite 18-20/12): Provedel 51 / Martinez Jo. 49, Doekhi 51, Vojvoda 51, Kone M. 51,
#   Alajbegovic 51 / Nico Gonzalez 49, Kolo Muani 51, Jones 45, Thuram 40, Bernardeschi 40; Comuzzo e Colombo indisponibili.
# SKY (pagina probabili G16, aggiornata 18/12 13:36): MARTINEZ JO. titolare (Provedel riserva), Nico Gonzalez, Bernardeschi,
#   Kolo Muani titolari; Doekhi, Vojvoda, Alajbegovic, Gudmundsson, Thuram fra le riserve; Jones non citato (.12);
#   COMUZZO squalificato.
# bwin 10/10 (bwin_eventi.json aggiornato a G16), mercati giocatore aperti. Assenti: Gudmundsson (Snai 2.50 NON usata,
#   regola G12), Comuzzo (squalificato), Colombo. THURAM quotato 1.83 (Snai 1.80) pur in panchina per Gazzetta e Sky.
# Snai lista 8/10 + Milan-Como e Roma-Juventus dalle schede evento; marcatori 7/7.
# Omonimi scartati: Lautaro Martinez (Inter), Leonardo Colombo (Monza), Thuram K. (Juventus, indisponibile).
# ===== GIORNATA 16 — passata locale 18/12/2026 14:43 =====
# GAZZETTA 24/25 e FANTACALCIO.IT invariati (P confrontata col JSON: solo le due correzioni manuali note). SOSFANTA invariata.
# SKY (aggiornata 18/12 14:28) invariata sui 25.
# bwin 10/10 ~14:35: 1X2 e O/U invariati. GUDMUNDSSON ricompare in tutti i mercati di Frosinone-Lazio (marcatore 3.25,
#   assist 4.50, cartellino 5.25): la regola G12 non si applica più, quote usate (Snai 2.50). Jones 5.75 (era 6.00),
#   Pulisic 3.60, Kone 9.00, Kalulu 21.00, assist Pellegrino 7.50; cartellini Pavlovic 3.90, Chalobah 5.00, Ramos 5.25,
#   Pulisic 5.75, Bernardeschi 3.50, Pellegrino 4.40, Skorupski 8.00, Vojvoda 4.75.
# Snai lista 8/10 (Frosinone-Lazio 2 a 2.10, era 2.05) + Milan-Como e Roma-Juventus dalle schede invariate;
#   marcatori 7/7: Jones 5.00 (era 4.50), Vojvoda 12.00 (era 9.00), resto invariato.
# ===== GIORNATA 16 — passata locale 18/12/2026 15:35 =====
# GAZZETTA 25/25 (Roma-Juventus e Fiorentina-Bologna 18/12 14:51-14:53, Genoa-Udinese 15:30, Frosinone-Lazio 15:33):
#   Roma-Juve ora Nico-Conceicao 70-30 (Nico favorito, era 30%) e Kone-De Roon 55-45 (il parser legge Kone 0.90:
#   il ballottaggio e' scritto senza trattino, corretto a mano a .55; Nico corretto a .70). Resto invariato.
# FANTACALCIO.IT invariato (solo la correzione manuale nota su Martinez Jo.). SOSFANTA e SKY (18/12 14:28) invariate.
# bwin 10/10 ~15:45: Lecce 8.75 (era 8.50), O/U Lecce-Inter 1.46/2.55, Frosinone-Lazio O/U 1.36/2.87; Gudmundsson 3.30
#   (assist 4.80, cartellino 5.00), Pulisic 3.70 (cartellino 6.00), assist Doekhi 15.50, cartellini Doekhi 4.60,
#   Gallo 6.00, Lulli 4.50, Woltemade 5.00.
# Snai lista 8/10 (Frosinone 3.10, Torino-Cagliari X 3.20) + Milan-Como e Roma-Juventus dalle schede invariate;
#   marcatori 7/7 invariati.
# ===== GIORNATA 16 — passata locale 18/12/2026 16:35 =====
# GAZZETTA 25/25 (Fiorentina-Bologna aggiornata 16:05, valori invariati), FANTACALCIO.IT e statistiche invariati
#   (P confrontata col JSON: solo le correzioni manuali note su Martinez Jo., Kone e Nico Gonzalez).
# SOSFANTA ribalta il portiere Inter: MARTINEZ JO. 51 / Provedel 49 (era 49/51); Bernardeschi 45 (era 40).
# SKY (aggiornata 18/12 16:13) invariata sui 25.
# bwin 10/10 ~16:45: Lecce-Inter 9.00/5.75/1.28 (era 8.75/5.75/1.29), O/U 1.46/2.50; resto 1X2/O-U invariato.
#   Jones 6.00 (era 5.75); assist Gallo 9.25; cartellini Gallo 6.25, Provedel 16.00.
# Snai lista 8/10: Sassuolo-Parma 1.85/3.60/4.25, Lecce-Inter Under 2.60; dalle schede Milan-Como 2 a 2.70,
#   Roma-Juventus 2 a 4.00. Marcatori 7/7: Kolo Muani 3.75 (era 3.50), resto invariato.
# ===== GIORNATA 16 — passata locale 18/12/2026 18:35 (Frosinone-Lazio IN CORSO dalle 18:30) =====
# FROSINONE-LAZIO: formazioni UFFICIALI (SosFanta 100%/5%, fantacalcio.it): DOEKHI e GUDMUNDSSON IN PANCHINA (titolari
#   Provstgaard e Leite in difesa, Isaksen-Noslin-Zaccagni in attacco). Gazzetta e Sky hanno tolto la partita -> None.
#   Quote giocatore di Frosinone-Lazio azzerate (mercati pre-partita chiusi; con le quote vecchie il floor di mercato
#   li rimetterebbe in campo). 1X2/O-U pre-partita lasciati in dati.json.
# GAZZETTA 23/25 (Frosinone-Lazio rimossa), FANTACALCIO.IT e statistiche invariati sugli altri (correzioni manuali note su
#   Martinez Jo., Kone, Nico Gonzalez). SOSFANTA invariata sulle altre partite. SKY (18/12 18:37) invariata sui 25.
# bwin 9/10 ~18:45 (Frosinone-Lazio live, non riletta): Lecce-Inter 8.75/5.75/1.29, Sassuolo-Parma 1.85/3.60/3.90,
#   Roma-Juventus 1.90/3.50/3.75 con O/U 1.65/2.10. Pulisic 3.50 (era 3.70), Lulli 7.00 (era 7.75); cartellini
#   Provedel 15.50, Jones 7.50, Kone 3.40, Bernardeschi 3.70, Vojvoda 5.50.
# Snai lista 7/10 (Torino-Cagliari 2.00/3.20/4.00, Venezia-Monza 2 a 3.10, Genoa 2.30) + schede Milan-Como 2.50/3.40/2.75
#   e Roma-Juventus invariata; marcatori 7/7 invariati.
P = [
("Martinez Jo.","P","Inter","Lecce-Inter",.12,.51,.45,.90,None,None,None,13.0,0,"⚠️ Ballottaggio con Provedel: titolare per Sky (18/12 16:13) e ora anche per SosFanta (51%); Gazzetta 45% (17/12 20:28), riserva per fantacalcio.it. Cartellino bwin 13.00."),
("Provedel","P","Inter","Lecce-Inter",.90,.49,.55,.12,None,None,None,15.5,0,"⚠️ Ballottaggio con Martinez Jo.: titolare per fantacalcio.it, Gazzetta 55%, SosFanta 49%; riserva per Sky (18/12 18:37). Cartellino bwin 15.50. Si gioca stasera alle 20:45."),
("Skorupski","P","Bologna","Fiorentina-Bologna",.90,.95,.90,.90,None,None,None,8.0,0,"Titolare per tutte e quattro le fonti (Gazzetta 18/12 14:53). Cartellino bwin 8.00."),
("Lulli","D","Roma","Roma-Juventus",.90,.95,.90,.90,7.0,12.0,5.5,4.5,0,"Titolare per tutte e quattro le fonti (Gazzetta 18/12 14:51). Marcatore bwin 7.00 / Snai 12.00, assist bwin 5.50."),
("Comuzzo","D","Torino","Torino-Cagliari",0.0,0.0,0.0,0.0,None,None,None,None,0,"🔴 Squalificato (Sky), indisponibile per Gazzetta, fantacalcio.it e SosFanta. Assente dai mercati bwin di Torino-Cagliari."),
("Doekhi","D","Lazio","Frosinone-Lazio",.12,.05,None,None,None,None,None,None,0,"🔴 IN PANCHINA nella formazione ufficiale di Frosinone-Lazio (in corso dalle 18:30): in difesa giocano Provstgaard e Leite. Può solo subentrare. Quote pre-partita non più valide."),
("Pavlovic","D","Milan","Milan-Como",.90,.95,.90,.90,16.0,25.0,16.0,3.9,0,"Titolare per tutte e quattro le fonti (Gazzetta 17/12 19:49). Marcatore bwin 16.00 / Snai 25.00, cartellino bwin 3.90."),
("Vojvoda","D","Udinese","Genoa-Udinese",.60,.51,.90,.12,8.25,12.0,7.25,5.5,0,"⚠️ Ballottaggio con Palma: titolare per Gazzetta (18/12 15:30), fantacalcio.it 60%, SosFanta 51%; riserva per Sky. Marcatore bwin 8.25 / Snai 12.00, cartellino bwin 5.50."),
("Kalulu","D","Juventus","Roma-Juventus",.90,.95,.90,.90,21.0,33.0,13.0,4.5,0,"Titolare per tutte e quattro le fonti (Gazzetta 18/12 14:51). Marcatore bwin 21.00 / Snai 33.00."),
("Chalobah","D","Como","Milan-Como",.60,.95,.90,.90,14.0,12.0,23.0,5.0,0,"Titolare per Gazzetta (17/12 19:49), SosFanta (95%) e Sky; ballottaggio 60% per fantacalcio.it. Marcatore bwin 14.00 / Snai 12.00."),
("Gallo","D","Lecce","Lecce-Inter",.90,.95,.90,.90,21.0,33.0,9.25,6.25,0,"Titolare per tutte e quattro le fonti (Gazzetta 17/12 20:28). Marcatore bwin 21.00 / Snai 33.00. Si gioca stasera alle 20:45."),
("Alajbegovic","C","Juventus","Roma-Juventus",.12,.51,.12,.12,4.6,4.0,6.0,4.1,0,"⚠️ Panchina per Gazzetta (18/12 14:51), fantacalcio.it e Sky; SosFanta 51% (con Nico Gonzalez). Quotato da entrambi i book (bwin 4.60, Snai 4.00)."),
("Gudmundsson A.","C","Lazio","Frosinone-Lazio",.12,.05,None,None,None,None,None,None,0,"🔴 IN PANCHINA nella formazione ufficiale di Frosinone-Lazio (in corso dalle 18:30), come dicevano tutte le fonti: il mercato che lo dava in campo si sbagliava. Può solo subentrare."),
("Kone M.","C","Roma","Roma-Juventus",.90,.51,.55,.90,9.0,9.0,9.0,3.4,0,"⚠️ Ballottaggio con De Roon: Gazzetta 55% (18/12 14:51), SosFanta 51%; titolare per fantacalcio.it e Sky. Marcatore bwin 9.00 / Snai 9.00, cartellino bwin 3.40."),
("Jones C.","C","Inter","Lecce-Inter",.40,.45,.12,.12,6.0,5.0,5.25,7.5,0,"⚠️ Ballottaggio con Mkhitaryan: fantacalcio.it 40%, SosFanta 45%; panchina per Gazzetta (17/12 20:28) e Sky (18/12 18:37). Marcatore bwin 6.00 / Snai 5.00."),
("Gonzalez N.","C","Juventus","Roma-Juventus",.40,.49,.70,.90,5.0,4.5,7.5,3.9,0,"⚠️ Titolare per Sky; Gazzetta 70% (18/12 14:51: ballottaggio ribaltato, ora Nico-Conceicao 70-30; prima 30%), fantacalcio.it 40%, SosFanta 49%. Marcatore bwin 5.00 / Snai 4.50."),
("Pulisic","C","Milan","Milan-Como",.90,.95,.90,.90,3.5,3.0,5.5,6.0,0,"Titolare per tutte e quattro le fonti (Gazzetta 18/12 17:56). Marcatore bwin 3.50 / Snai 3.00, assist bwin 5.50."),
("Politano","C","Napoli","Atalanta-Napoli",.90,.95,.55,.90,4.4,3.75,4.0,5.5,0,"Titolare per fantacalcio.it, SosFanta (95%) e Sky; ballottaggio 55% per Gazzetta (17/12 21:05). Marcatore bwin 4.40 / Snai 3.75, assist bwin 4.00."),
("Bernardeschi","C","Bologna","Fiorentina-Bologna",.40,.45,.55,.90,4.33,4.5,5.75,3.7,0,"⚠️ Ballottaggio con Mbangula: titolare per Sky, Gazzetta 55% (18/12 16:05), SosFanta 45%, fantacalcio.it 40%. Marcatore bwin 4.33 / Snai 4.50."),
("Pellegrino M.","A","Fiorentina","Fiorentina-Bologna",.90,.95,.90,.90,2.75,2.75,7.5,4.4,0,"Titolare per tutte e quattro le fonti (Gazzetta 18/12 14:53). Marcatore bwin 2.75 / Snai 2.75."),
("Woltemade","A","Juventus","Roma-Juventus",.90,.95,.90,.90,4.1,3.75,8.0,5.0,0,"Titolare per tutte e quattro le fonti (Gazzetta 18/12 14:51). Marcatore bwin 4.10 / Snai 3.75."),
("Ramos G.","A","Milan","Milan-Como",.90,.95,.90,.90,3.1,2.75,10.0,5.25,0,"Titolare per tutte e quattro le fonti (Gazzetta 17/12 19:49). Marcatore bwin 3.10 / Snai 2.75."),
("Kolo Muani","A","Juventus","Roma-Juventus",.90,.51,.90,.90,3.5,3.75,7.75,5.0,0,"Torna dopo la squalifica: titolare per Gazzetta (18/12 14:51), fantacalcio.it e Sky; SosFanta 51% (con Conceicao). Marcatore bwin 3.50 / Snai 3.75."),
("Colombo","A","Genoa","Genoa-Udinese",0.0,0.0,0.0,0.0,None,None,None,None,0,"🔴 Indisponibile per tutte le fonti (lesione del crociato, stagione finita). Assente dai mercati di entrambi i book."),
("Thuram","A","Inter","Lecce-Inter",.40,.40,.12,.12,1.83,1.8,4.1,6.5,0,"⚠️ Panchina per Gazzetta (17/12 20:28) e Sky; ballottaggio con Esposito per fantacalcio.it e SosFanta (40%). Ma entrambi i book lo quotano da titolare (bwin 1.83, Snai 1.80)."),
]
def devig(q, Mp): return None if not q else (1/q)/Mp
def floor_mkt(pg, r):
    if pg is None or r not in CAP: return None
    for t, f in CAP[r]:
        if pg >= t: return f
    return .30

if P_AUTO: P = P_AUTO
rows = []
for (n, r, sq, mt, fc, sf, gz, sky, qgb, qgs, qab, qcb, stale, nota) in P:
    m = S[mt]; casa = (m['home'] == sq)
    # P(gol): media delle stime devig dei due bookmaker
    # Il margine da usare per il de-vig e quello del book di provenienza; se quel book non
    # e fra le quote 1X2 di questa esecuzione (tipico quando le quote giocatore arrivano dalla
    # cache locale e le 1X2 da un'altra fonte) si ripiega sul primo margine disponibile.
    Mp_ = m['Mp']; Mp_def = next(iter(Mp_.values()))
    est = [devig(q, Mp_.get(b, Mp_def)) for q, b in ((qgb, 'bwin'), (qgs, 'snai')) if q]
    pg = mean(est) if est else None
    spread_g = (max(est)-min(est)) if len(est) > 1 else 0.
    pa = devig(qab, Mp_.get('bwin', Mp_def)); pc = devig(qcb, Mp_.get('bwin', Mp_def))
    # media pesata delle fonti editoriali
    src = {'fc': fc, 'sf': sf, 'gz': gz, 'sky': sky}
    wts = {k: (W[k]*STALE if (k == 'gz' and stale) else W[k]) for k in src if src[k] is not None}
    media = (sum(wts[k]*src[k] for k in wts)/sum(wts.values())) if wts else None
    fl = floor_mkt(pg, r); flag = ''
    if fl is None:   pgio = media if media is not None else .50
    elif media is None: pgio = fl
    elif fl <= media:   pgio = media                       # il mercato e solo un floor
    elif fl - media > .32: pgio = .6*fl + .4*media; flag = ' ⚠️'
    else: pgio = fl
    pgio = min(pgio, .97)
    cs = m['cs_home'] if casa else m['cs_away']
    pvit = m['p1'] if casa else m['p2']
    sub = m['lam_away'] if casa else m['lam_home']
    ctx = pvit - .33                                       # contesto: quanto e favorita la squadra
    amm = pc or 0
    malus = B_AMMONIZ*amm + B_ESPULS*(amm*R_ROSSO)
    bonus_gol = B_GOL*(pg or 0) + B_GOLVITT*(pg or 0)*pvit*Q_DECISIVO
    if r == 'P':
        ir = pgio*(B_CLEANSHEET*cs + B_GOLSUBITO*sub + B_RIGPARATO*P_RIG_PARATO
                   + B_AMMONIZ*amm + 2.2*ctx)
    elif r == 'D':
        ir = bonus_gol + B_ASSIST*(pa or 0) + malus + pgio*(B_CLEANSHEET*cs + 1.8*ctx)
    else:
        k = .9 if r == 'C' else .7
        ir = bonus_gol + B_ASSIST*(pa or 0) + malus + pgio*k*ctx
    # Voto base atteso: la media voto stagionale, ritirata verso 6.0 quando le presenze
    # sono poche. La fantamedia NON si somma: contiene gia i bonus, che l'IR stima in
    # prospettiva su questa partita; sommarle sarebbe un doppio conteggio. Resta come
    # riferimento storico e come segnale quando diverge molto dalla stima.
    st = ST.get(n) or {}
    mv, fm, pgio_st = st.get('mv'), st.get('fm'), st.get('pg') or 0
    mv_att = ((mv*pgio_st + MV_BASE*K_SHRINK)/(pgio_st + K_SHRINK)) if mv else MV_BASE
    # Se il giocatore non scende in campo non prendi zero: entra la riserva col cambio
    # automatico. Il costo di una presenza incerta e quindi la DIFFERENZA rispetto alla
    # riserva, non l'intero punteggio. Senza questa correzione il termine P_gioca*6,0
    # pesava piu della differenza fra una partita facile e una difficile.
    fanta = (R_PANCHINA
             + pgio*(MV_BASE - R_PANCHINA + W_MV*(mv_att - MV_BASE))
             + W_Q*ir)
    rows.append(dict(n=n, r=r, sq=sq, mt=mt, when=m['when'], pgio=pgio, pg=pg, pa=pa, pc=pc,
                     cs=cs, pvit=pvit, ir=ir, flag=flag, nota=nota, qg=qgb, qgs=qgs, qa=qab, qc=qcb,
                     spread_g=spread_g, books=len(est), mv=mv, fm=fm, pres=pgio_st,
                     mv_att=mv_att, fanta=fanta))
rows.sort(key=lambda x: -x['fanta'])
# formazione 3-4-3: i migliori per IR in ogni ruolo, con P(gioca) >= 0.40
# Un solo ordinamento (fanta atteso) decide tutto: la selezione e le etichette.
# Il rischio di presenza e una dimensione SEPARATA, non va mescolata col consiglio.
titolari, panchina = [], []
for r, k in MODULO.items():
    cand = [x for x in rows if x['r'] == r]   # gia ordinati per fanta atteso
    ok = [x for x in cand if x['pgio'] >= .40]
    sel = (ok + [x for x in cand if x not in ok])[:k]
    resto = [x for x in cand if x not in sel]
    for x in sel: x['titolare'], x['slot'] = True, 'titolare'
    for i, x in enumerate(resto):
        x['slot'] = 'riserva' if (i == 0 and x['pgio'] >= .40) else (
                    'alternativa' if x['pgio'] >= .40 else 'fuori')
    titolari += sel; panchina += resto
for x in rows:
    x.setdefault('titolare', False); x.setdefault('slot', 'fuori')
    x['rischio'] = ('sicuro' if x['pgio'] >= .75 else
                    'ballottaggio' if x['pgio'] >= .40 else 'panchina')
json.dump({'rows': rows, 'titolari': [x['n'] for x in titolari]}, open('/tmp/rows.json','w'))
f = lambda v: '  n.d.' if v is None else f'{v*100:5.1f}%'
print(f"{'#':<3}{'GIOCATORE':<17}{'R':<2}{'SQUADRA':<11}{'GIOCA':>7}{'MV':>6}{'FM':>6}"
      f"{'GOL':>7}{'ASS':>7}{'AMM':>7}{'IR':>7}{'FANTA':>7}  ")
print('-'*99)
for i, x in enumerate(rows, 1):
    star = '★' if x['titolare'] else ' '
    mv = f"{x['mv']:.2f}" if x['mv'] else '  —'
    fm = f"{x['fm']:.2f}" if x['fm'] else '  —'
    print(f"{i:<3}{x['n']+x['flag']:<17}{x['r']:<2}{x['sq']:<11}{f(x['pgio'])}{mv:>6}{fm:>6}"
          f"{f(x['pg'])}{f(x['pa'])}{f(x['pc'])}{x['ir']:>7.2f}{x['fanta']:>7.2f} {star}")
print('\nFORMAZIONE 3-4-3:')
for r in 'PDCA':
    print(f"  {r}: " + ', '.join(x['n'] for x in titolari if x['r'] == r))
