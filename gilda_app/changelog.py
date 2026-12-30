"""Cronologia delle versioni rilasciate, mostrata in Impostazioni -> Changelog.

Unica fonte da aggiornare ad ogni release (in cima, più recente per prima), insieme al
numero in version.py. Le note sono per l'utente finale: descrivono cosa cambia per chi
usa il programma, non i dettagli tecnici del come."""

CHANGELOG: list[dict] = [
    {
        "version": "3.0.5",
        "date": "30-12-2026",
        "notes": [
            "Stato dei server (in basso, nella scheda BDO e nel riquadro BDO della dashboard) e banner della manutenzione: ora si ricavano dagli avvisi ufficiali, senza chiave API e senza servizi esterni. Fuori da una manutenzione annunciata c'è scritto \"Nessuna manutenzione\" (non più \"Online\": un guasto non annunciato non si può vedere); durante la manutenzione annunciata diventa \"In manutenzione, secondo l'avviso\" con il tempo che manca, e restano i pulsanti \"+1 ora\" e \"È già finita\". Vale per EU e NA; per le altre regioni compare \"n/d\". Una manutenzione annunciata a giornata iniziata (per esempio una temporanea nel pomeriggio) ora viene riconosciuta leggendone l'orario dall'avviso, anche se cade fuori dall'orario solito. La chiave API di bdoalerts.net serve solo più per il confronto con la gilda in gioco.",
        ],
    },
    {
        "version": "3.0.4",
        "date": "30-12-2026",
        "notes": [
            "Scheda BDO e dashboard: i timer (reset giornaliero e settimanale, consegna imperiale, reset commercio e baratto, ciclo giorno/notte e prossimi boss) ora si calcolano dentro il programma dagli orari fissi del gioco, presi dal sito ufficiale, e funzionano senza chiave API. Valgono per le regioni EU e NA; con le altre compare un messaggio. Gli orari dei boss sono la tabella ufficiale (ora dell'Europa centrale o del Pacifico, con il cambio d'ora). Se il sito ufficiale modifica quella tabella, sotto l'elenco dei boss compare un avviso: gli orari potrebbero non essere aggiornati. Il reset di Black Shrine non c'è più: non esiste una fonte sicura per il suo orario.",
        ],
    },
    {
        "version": "3.0.3",
        "date": "30-12-2026",
        "notes": [
            "Scheda BDO: avvisi, manutenzioni e patch notes ora si leggono direttamente dal sito ufficiale del gioco, senza bisogno di una chiave API (prima passavano da bdoalerts.net). L'orario preciso della manutenzione si legge dall'avviso come prima. Se il sito del gioco cambia aspetto e il programma non riesce più a leggerlo, le notizie vanno in pausa con un messaggio chiaro e si riprova ogni ora (o subito con il pulsante Aggiorna), senza che il resto del programma ne risenta. Lo stato dei server, i timer e i dati della gilda usano ancora la chiave.",
        ],
    },
    {
        "version": "3.0.2",
        "date": "09-11-2026",
        "notes": [
            "Registro eventi: se si ricostruisce lo storico di un membro e questo cambia la sua lista (per esempio da ex membro a membro attuale), oltre a \"Ricostruito lo storico movimenti\" compare anche il movimento vero (Rientro, Uscita, Bannato), con il suo colore e nei filtri. Prima restava solo la riga neutra dello storico.",
        ],
    },
    {
        "version": "3.0.1",
        "date": "04-11-2026",
        "notes": [
            "Dashboard: cambiando il colore d'accento in Impostazioni, la scritta \"Ingressi negli ultimi 30 giorni\" e il pallino della legenda del grafico restavano del colore di prima fino al riavvio; ora cambiano subito, come il resto.",
        ],
    },
    {
        "version": "3.0",
        "date": "03-11-2026",
        "notes": [
            "Nuova copertina della dashboard: in alto il logo, il numero dei membri attuali in grande (\"94 / 100\") con la barra dei posti, un grafico e a lato ex membri e bannati; sotto, nella stessa scheda, Calendario, BDO, Note e Impostazioni con la loro anteprima (le Note mostrano cinque righe invece di tre). Ogni zona è cliccabile e porta alla sua scheda: il numero ai Membri attuali, il grafico alle Statistiche, ex membri e bannati alle loro liste, le quattro sezioni alle loro schede. Il riquadro \"Statistiche\" non c'è più (si apre dal grafico o dalla barra laterale). I numeri salgono da zero quando il programma si apre. Con la finestra stretta (sotto circa 1130 pixel) il grafico passa sotto ai numeri e le sezioni vanno su due file.",
            "Il grafico ha quattro viste, da scegliere con i pulsanti in alto: Ingressi e uscite (ultimi 12 mesi), Andamento (membri attuali nel tempo, con il tetto), Anzianità (da quanto sono in gilda, con la riga \"Senza data\") e Nazioni (le prime sei dei membri attuali, con bandiera, barra e numero). Le uscite si conoscono solo da quando il programma le registra: i mesi prima restano vuoti e una nota dice da quando.",
            "Impostazioni → Posti della gilda: il numero massimo di membri (100 di base, come in Black Desert). Se si supera, niente si blocca: la barra dei posti diventa ambra e dice di quanto (\"3 oltre il tetto\").",
            "Colore d'accento: quello di base diventa il viola Night Shade (era il turchese). In Impostazioni → Colore d'accento si sceglie tra cinque colori: viola Night Shade, turchese (quello di prima), blu, fucsia e ardesia; il cambio è immediato e resta salvato. Nei periodi di festa (Halloween, Natale) vince il colore del tema stagionale, poi torna quello scelto.",
            "Membri attuali, Ex membri e Bannati: cliccando una riga si apre a destra la scheda del membro con i dati principali: nome e main, nazione con la bandiera, Discord con il pulsante Copia, da quando è in gilda (o quando è uscito o è stato bannato, con il motivo del ban), la nota per intero e gli ultimi passaggi (con \"Mostra altro\"). Nei membri nuovi o rientrati da poco c'è l'etichetta \"Nuovo\" o \"Rientrato\"; per chi non ha la data di ingresso la scheda lo dice e propone di inserirla. In basso i pulsanti Modifica e Sposta.",
            "La scheda si chiude con la X, con Esc, cliccando di nuovo la stessa riga o in un punto vuoto; cliccando un'altra riga cambia membro. La tabella usa tutta la larghezza finché è chiusa e si restringe quando si apre; con la finestra stretta la scheda si sovrappone alla tabella senza restringerla. Doppio clic per modificare e tasto destro funzionano come prima.",
            "Etichette colorate al posto delle scritte: in dashboard, Ultimi movimenti mostra Entrato e Rientrato in verde, Uscito e Bannato in rosso; nei Compleanni gli ex membri hanno l'etichetta \"Ex membro\". Nella ricerca globale lo stato è un'etichetta (Attuale in verde, Ex membro in ambra, Bannato in rosso); nel Registro eventi il tipo di evento è un'etichetta verde, rossa o grigia, e le righe restano tutte neutre invece di colorarsi per intero.",
            "Bandiere: nella ricerca globale la nazione ha la bandiera (o le due bandiere per la doppia nazionalità), come nelle liste dei membri. Nelle Statistiche la distribuzione per nazione diventa una classifica con bandiera, nome, barra proporzionale e numero di membri (le prime 15); il mouse sopra una nazione mostra sempre i nomi e il tasto destro le stesse opzioni di prima. Il riquadro \"Top nazioni\" non c'è più nella fila delle informazioni, che ha quattro riquadri (Ultimi movimenti, Compleanni, Anniversari in gilda, Timer BDO): le nazioni stanno nel grafico della copertina e nelle Statistiche.",
            "Dashboard, Ultimi movimenti: il riquadro \"Ultimi ingressi\" mostra, per ogni membro, il movimento più recente: entrato (data di ingresso registrata, per chi è tra i membri attuali), rientrato (da ex membro o bannato), uscito o bannato. I passaggi tra ex membro e bannato non compaiono. Il conteggio \"Ingressi negli ultimi 30 giorni\" non cambia. Data, nome ed etichetta stanno sulla stessa linea e le etichette hanno tutte la stessa larghezza.",
            "Dashboard, Compleanni e Anniversari in gilda: le liste sono sempre piene. Mostrano i prossimi sei anche se il più vicino è fra qualche mese (prima si guardava solo ai 14 e ai 30 giorni successivi e il riquadro poteva restare vuoto). Gli ex membri restano indicati e le righe di oggi restano evidenziate. Tutti i riquadri della fila hanno sei righe.",
            "Interfaccia in inglese: \"Former members\" diventa \"Ex members\" ovunque compaia (liste, statistiche, ricerca, dashboard, scheda BDO). In italiano non cambia niente.",
            "Avviso di nuova versione a programma aperto: invece della piccola finestrella grigia in alto (che finiva sopra la barra del titolo e si notava poco) ora compare una striscia a tutta larghezza, nel colore d'accento (segue anche i temi stagionali), subito sotto la barra del titolo, con il pulsante \"Vedi\" ben visibile. Sta sopra le schede senza coprire niente, si vede da qualunque scheda e resta finché non la chiudi con la X.",
            "Temi di festa: il gruppo di decorazioni (zucche, pupazzo e rametti) sta sotto i riquadri delle informazioni, al centro.",
            "Il file .exe ora ha le sue informazioni di identità (Proprietà → Dettagli: nome del prodotto, autore, descrizione, versione, licenza), prese dal numero di versione del programma. Un eseguibile che si presenta viene sospettato meno dagli antivirus, e con l'aggiornamento automatico serve a evitare i falsi allarmi.",
            "Statistiche: i riquadri \"Membri con più rientri\" e \"Motivi di ban più comuni\" compaiono solo quando c'è qualcosa da elencare (prima restavano con scritto \"Nessun dato disponibile\").",
            "Spostando un membro da una lista all'altra la nota è solo \"opzionale\": non suggerisce più il motivo del ban. Nella scheda del membro bannato il motivo del ban compare solo se è stato scritto (niente riga vuota).",
            "Statistiche, distribuzione per nazione: con la pagina larga la classifica va su due colonne (la prima metà a sinistra, il resto a destra), così occupa metà altezza e lascia più posto ai riquadri sotto; con la finestra stretta resta su una colonna.",
            "Il programma ricorda la finestra: si apre a tutto schermo (la prima volta, e finché lo si chiude così) e dopo un aggiornamento o un riavvio ritrova la finestra com'era, ingrandita oppure in finestra con la sua posizione e le sue misure. Prima ripartiva sempre in una finestra piccola da ingrandire a mano. Se la finestra salvata cade su uno schermo che non c'è più, torna visibile da sola.",
            "Dashboard, Ultimi movimenti e Compleanni: le righe hanno tutte la stessa altezza, una linea sola. Prima, con i nomi lunghi, alcune righe diventavano alte il doppio e lasciavano vuoti tra una riga e l'altra. Ora un nome troppo lungo si accorcia con \"…\" (passandoci sopra con il mouse si legge intero); nei Compleanni si accorcia il nome e non l'età (\"— compie 36 anni\"). Le righe senza etichetta usano anche lo spazio dell'etichetta. Le righe di tutti i riquadri delle informazioni (anche Anniversari e Timer BDO) sono più alte e distanziate, per leggersi meglio a tutto schermo.",
        ],
    },
    {
        "version": "2.9",
        "date": "28-10-2026",
        "notes": [
            "Dashboard, Ultimi ingressi: chi torna tra i membri attuali da ex membro o da bannato ora compare anche lì, con la data del rientro e la scritta \"rientrato\"; prima, restando la sua data di ingresso quella originale, non veniva segnalato. Anche il conteggio \"Ingressi negli ultimi 30 giorni\" comprende i rientri.",
            "Nuova scheda Registro eventi (prima di Statistiche): tiene lo storico delle operazioni fatte nel programma, con data e ora, dalla più recente. In verde chi entra in gilda o torna tra i membri attuali, in rosso chi passa da membro a ex membro o bannato; senza colore le altre operazioni: cambi di nome, modifiche ai dati, correzioni dello storico, eliminazioni, importazioni, azzeramenti, ripristini e backup fatti a mano. Si può filtrare per tipo e cercare per nome, e un doppio click su una riga porta al membro. Di norma si vedono gli ultimi 60 giorni, per tenere leggera la scheda: la ricerca e la casella \"Mostra tutto\" arrivano a ogni evento. Registra da ora in poi; all'aggiornamento recupera anche dallo storico già presente gli eventi con data certa degli ultimi 90 giorni (ingressi, passaggi di lista, cambi di nome), mentre le modifiche ai dati fatte in passato non si possono recuperare perché non erano mai state registrate. Le righe restano anche se il membro viene eliminato.",
            "Tema di Natale, dall'8 dicembre al 6 gennaio (si accende e si spegne da solo, come quello di Halloween): schermata di caricamento con il gatto con il cappellino da Babbo Natale, logo natalizio nelle intestazioni, icona del programma nella finestra e nella barra delle applicazioni, colore blu zaffiro dei pulsanti e decorazioni (cornice dorata e argentata, pallina appesa, pupazzo di neve, renna, candele, lanterna, fiocchi di neve sparsi) negli angoli e nei vuoti di dashboard, liste e altre schede. La scritta \"Buone Feste\" compare dal 24 dicembre al 1 gennaio. Si può provare fuori stagione da Impostazioni → Tema stagionale → \"Prova: Natale\".",
        ],
    },
    {
        "version": "2.8",
        "date": "23-10-2026",
        "notes": [
            "Temi stagionali: nei periodi di festa il programma cambia aspetto da solo. Per ora c'è Halloween (dal 21 ottobre al 2 novembre): schermata di caricamento a tema (compare in dissolvenza sopra quella normale dell'exe), logo delle intestazioni, icona del programma nella finestra e nella barra delle applicazioni, colore arancione dei pulsanti e decorazioni (ragnatele, ragno, zucche, pipistrelli, teschi, corvo) negli angoli e nei vuoti di dashboard, liste e altre schede, senza coprire nulla e senza intercettare i clic. Il 31 ottobre e il 1 novembre compare anche la scritta \"Buon Halloween\" nel caricamento e in dashboard. Anche la schermata dell'aggiornamento automatico segue il tema. Finita la festa torna tutto normale da solo, anche a programma aperto (si controlla a mezzanotte); l'icona del file .exe, invece, resta sempre quella normale. Natale (dall'8 dicembre al 6 gennaio) è previsto e si accende quando ci sono le sue immagini.",
            "Impostazioni → Tema stagionale: Automatico (default), Sempre normale, oppure \"Prova: Halloween\" per vederlo fuori stagione.",
        ],
    },
    {
        "version": "2.7.3",
        "date": "23-10-2026",
        "notes": [
            "Scheda BDO: sotto lo stato dei server c'è ora un blocco con la manutenzione in corso o annunciata: titolo a colori con la fascia oraria (\"Manutenzione temporanea · oggi, 10:00 – 12:00\"; passando il mouse si vede la fonte: avviso ufficiale, stima o servizio esterno) e, per le temporanee, il motivo scritto nell'avviso ufficiale (\"Maintenance Reason\", nel testo originale in inglese) su righe separate, con una barra colorata a sinistra. Le ordinarie non hanno un motivo e mostrano solo il titolo. La frase lunga sull'orario non c'è più.",
            "Programma sempre aperto: il controllo di una nuova versione si ripete ogni 6 ore anche a programma aperto (prima solo all'avvio); se ne trova una compare una striscia in alto con \"Vedi\", che non interrompe quello che si sta facendo. A mezzanotte, se il calendario era sul giorno appena finito, passa al giorno nuovo (così \"Aggiungi evento\" non propone la data di ieri), e si ricontrolla se servono nuove festività.",
            "Scheda BDO: nuovo riquadro \"Ultime patch note\" con le ultime tre (titolo, data e link al sito), cioè cosa cambia a ogni manutenzione. Si aggiorna circa una volta all'ora, con una sola richiesta in più.",
        ],
    },
    {
        "version": "2.7.2",
        "date": "23-10-2026",
        "notes": [
            "Dashboard: se ci sono più manutenzioni vicine (per esempio una ordinaria in corso e una temporanea annunciata per il giorno dopo) compare un banner per ciascuna, impilati uno sotto l'altro (al massimo tre), ognuno con il suo colore e il suo orario. Con una sola manutenzione non cambia nulla. L'orario di ogni manutenzione si legge dal suo avviso ufficiale.",
            "Manutenzioni temporanee: durante la manutenzione il banner dice \"Manutenzione temporanea in corso\" e il riquadro BDO aggiunge \"temporanea\" ai dettagli, così non si distingue solo dal colore.",
        ],
    },
    {
        "version": "2.7.1",
        "date": "23-10-2026",
        "notes": [
            "Avvisi di manutenzione: il giovedì sera, dopo la fine della manutenzione ordinaria, il programma continuava a considerare \"l'avviso\" quello di giovedì (già finito) e non mostrava il banner di un'altra manutenzione annunciata per il giorno dopo (per esempio una temporanea), fino a mezzanotte. Ora, passata mezz'ora dalla fine (il tempo del banner verde), passa all'avviso successivo, e lo stesso vale per la scheda BDO.",
        ],
    },
    {
        "version": "2.7",
        "date": "19-10-2026",
        "notes": [
            "Orario della manutenzione letto dall'avviso ufficiale: il programma legge dalla pagina dell'avviso (quella linkata nelle news) l'orario reale e la durata, quindi non deve più indovinare (4 ore, 2 ore per le temporanee, orari diversi dal solito). Quando l'orario viene dall'avviso la scritta è \"In manutenzione, secondo l'avviso (fine tra …)\" invece di \"stimata\". Se il sito cambia o non risponde, il programma ripiega sulla stima. La pagina si rilegge ogni 15 minuti nel giorno della manutenzione, per cogliere eventuali aggiornamenti.",
            "Stima di riserva corretta: l'orario segue l'ora di Los Angeles (01:00), come negli avvisi ufficiali, invece dell'UTC. Così in Italia resta 10:00-14:00 tutto l'anno e, per i pochi giorni in cui il cambio d'ora europeo e quello americano non coincidono (circa una settimana in autunno, tre in primavera), il programma segna da solo 9:00-13:00, come accade davvero. In Impostazioni → Server BDO il campo di inizio è \"ora di Los Angeles\" (di default 1:00), con la durata ordinaria, quella delle temporanee (2 ore) e l'equivalente sul proprio PC.",
            "Manutenzioni temporanee (fuori dal solito giovedì, titolo tipo \"Oct 16, 2026 (Fri) - Temporary Maintenance\"): ora il programma le riconosce, con avviso in dashboard, stato \"In manutenzione\" e orario previsto. Prima il titolo, scritto con il mese abbreviato e l'anno, non veniva capito e non compariva nulla.",
            "Le manutenzioni che non fermano il gioco (come \"Central Market Maintenance\", circa 20 minuti) non fanno più comparire \"In manutenzione\" per i server; nella scheda BDO restano in lista ma non in rosso.",
            "Colori degli avvisi di manutenzione: arancione per una manutenzione ordinaria annunciata, rosso per una temporanea/straordinaria annunciata e per qualunque manutenzione in corso. Il colore è lo stesso nel banner in cima alla dashboard, nella riga del riquadro BDO e nella scheda BDO. Per le temporanee il testo dice anche \"temporanea\".",
            "Dashboard: il riquadro BDO non si allarga più durante una manutenzione (titolo \"In manutenzione\" e dettagli sotto, in carattere normale); la riga \"annunciata per il…\" compare solo prima che la manutenzione cominci.",
            "Dashboard: quando una manutenzione finisce compare in alto un banner verde per 30 minuti. Se la fine si basa solo sull'orario previsto dice \"Manutenzione terminata (fine prevista alle 12:00): i server dovrebbero essere tornati online\"; se la fine è certa (si è premuto \"È già finita\" nella scheda BDO, o il servizio esterno ha visto i server tornare online) dice \"I server sono tornati online\". Se dopo la fine prevista si preme \"+1 ora\", torna il banner rosso.",
            "Stato dei server: se l'annuncio della manutenzione arriva dopo lo stato dei server, footer, scheda BDO e dashboard si aggiornano subito invece di aspettare fino a 30 secondi.",
        ],
    },
    {
        "version": "2.6",
        "date": "13-10-2026",
        "notes": [
            "Stato dei server durante la manutenzione: il servizio esterno spesso continua a dire \"online\" a server spenti. Nel giorno di una manutenzione annunciata, dentro l'orario previsto (di default 08:00-12:00 UTC, cioè 10-14 in Italia con l'ora legale, 9-13 con l'ora solare), il programma ora mostra \"In manutenzione (stimata)\" con il tempo rimasto, nel footer, nella scheda BDO e in dashboard. Se il servizio esterno segnala davvero la manutenzione, vale quello che dice lui. Finita la finestra si torna allo stato dato dal servizio. Vale per Europa e Nord America (PC).",
            "Dashboard: l'avviso rosso di manutenzione ora riporta l'orario stimato (\"dalle 10:00 alle 14:00\") e sparisce quando la manutenzione finisce, invece di restare fino a mezzanotte.",
            "Scheda BDO: durante la manutenzione stimata compaiono \"+1 ora\" (se si allunga, come capita fino alle 15) e \"È già finita\". In Impostazioni → Server BDO si possono cambiare l'orario di inizio (UTC) e la durata, con l'equivalente sul proprio PC.",
            "Calendario: \"Copia evento\" nel menu del tasto destro di un evento; poi, con il tasto destro su un giorno qualsiasi, \"Incolla evento singolo\" (una sola occorrenza), \"Incolla serie (con ripetizione)\" (mantiene la ricorrenza; se la serie aveva una fine, si sposta con l'inizio) oppure \"Incolla e modifica...\" (form già compilato). La voce della serie compare solo se l'evento copiato si ripete. L'evento copiato resta disponibile finché non si chiude il programma.",
            "Calendario: tasto destro su un giorno → \"Nuovo evento qui\" (prima serviva il doppio clic).",
            "Copia di sicurezza notturna: se il programma resta aperto per giorni (PC sempre acceso), alle 02:00 ne fa una copia automatica, oltre a quella dell'avvio. Se il PC era in sospensione, la copia si fa appena torna attivo. Si tengono le ultime 30 copie automatiche e se ne può ripristinare una da Impostazioni → Backup. Se la copia non riesce, compare un avviso e viene annotato in errori.log.",
            "Novità dopo un aggiornamento: al primo avvio dopo l'aggiornamento compare una finestra con le novità della versione, una volta sola (se si salta una versione, anche quelle saltate). Si può rivedere da Impostazioni → \"Novità di questa versione\".",
        ],
    },
    {
        "version": "2.5",
        "date": "05-10-2026",
        "notes": [
            "Avviso doppioni: aggiungendo un membro (o cambiando il Family Name di uno esistente), se quel nome c'è già in una qualunque lista (attuali, ex membri, bannati) compare un avviso con le persone trovate. Da lì si può aprire direttamente la scheda del membro già presente, andare avanti comunque o tornare al modulo. Anche il controllo dei doppioni dell'import da Excel non distingue più tra maiuscole e minuscole.",
            "Dashboard → Compleanni: ora compaiono anche quelli degli ex membri, con \"(ex membro)\" accanto al nome; il giorno del compleanno la riga diventa ambra (verde per i membri attuali). I bannati restano esclusi. Il riquadro mostra fino a 8 compleanni invece di 6, con precedenza ai membri attuali a parità di data.",
            "Calendario: tasto destro su un evento nella colonna di destra per copiare la nota (\"Copia nota\"), copiare titolo e nota insieme, modificare, eliminare o duplicare l'evento. \"Duplica evento\" apre il form già compilato con titolo, nota, colore e ricorrenza dell'originale: di solito basta cambiare la data.",
            "Finestre di aggiunta/modifica membro e di evento del calendario: ora si possono spostare trascinandole dal titolo (o da un punto vuoto del riquadro), per leggere quello che c'è sotto. Non restano mai fuori dalla finestra e, alla riapertura, tornano sempre al centro.",
            "Una sola copia del programma alla volta: se lo si apre mentre è già aperto, la finestra già esistente torna in primo piano invece di aprirne una seconda sullo stesso database (che avrebbe mostrato dati non aggiornati).",
            "Registro degli errori: se il programma incontra un errore imprevisto (o si chiude all'improvviso) lo annota nel file \"errori.log\", accanto al programma, con data e versione. Se qualcosa non funziona basta mandare quel file per capire cos'è successo (un file vuoto significa nessun errore).",
            "Ricostruisci storico: prima di sostituire lo storico di un membro il programma fa ora una copia di sicurezza del database (recuperabile da Impostazioni → Ripristina), come già avviene per spostamenti, import e azzeramento. Se la copia non riesce, lo storico non viene toccato.",
            "Importa da Excel: un file creato con \"Esporta in Excel\" ora si può reimportare correttamente (prima la scheda Membri attuali scambiava le colonne e le intestazioni venivano scambiate per persone). Un errore di lettura del file ora viene sempre segnalato.",
            "Aggiornamento automatico: i dati dell'utente (database, copie di sicurezza, registro errori) non vengono mai sostituiti, nemmeno se finiscono per errore nel pacchetto di una release.",
            "Profilo BDO: se il giocatore ha nascosto la gilda dal proprio profilo compare \"Sconosciuta (profilo privato)\" invece di \"Nessuna gilda\"; quando il livello di un personaggio non è visibile non compare più un fuorviante \"livello 0\".",
            "Stato dei server e avvisi BDO: se la connessione cade a metà di una risposta, i controlli successivi ripartono regolarmente invece di fermarsi fino al riavvio. Festività: una risposta vuota o non valida dalla fonte online non cancella più le date già salvate.",
        ],
    },
    {
        "version": "2.4",
        "date": "30-09-2026",
        "notes": [
            "Calendario e dashboard: se il programma resta aperto per più giorni, \"oggi\" ora avanza da solo (il programma controlla ogni minuto), invece di restare fermo al giorno in cui era stato aperto.",
            "Dashboard: nuovo avviso rosso in cima quando c'è una manutenzione annunciata (\"Oggi\"/\"Domani\"/la data), cliccabile per aprire la scheda BDO. Quando inizia, il testo diventa \"In manutenzione\" (con il tempo restante) invece di sparire subito, e resta visibile finché il server non torna online da solo.",
            "Nuovo membro: anche nel form di aggiunta c'è ora il pulsante \"Profilo BDO...\", per vedere le caratteristiche di un giocatore (scrivendone il Family Name) prima ancora di deciderne l'ingresso in gilda, senza doverlo salvare prima.",
            "Impostazioni: aggiunti titolo e descrizione alla sezione \"Azzera database\", coerenti con le altre sezioni.",
            "Aggiornamento automatico: la schermata con la barra di avanzamento non passa più in secondo piano nel momento del passaggio tra il programma vecchio e quello nuovo.",
        ],
    },
    {
        "version": "2.3",
        "date": "28-09-2026",
        "notes": [
            "Profilo BDO: elenco completo dei personaggi (non più troncato a 12), raggruppati per classe e ordinati per livello, con i nomi; nuova sezione \"Vite da mestierante\" (raccolta, pesca, lavorazione...); la finestra ora scorre invece di crescere all'infinito. L'attesa per un profilo non ancora in memoria arriva fino a 30 secondi (prima si interrompeva dopo pochi secondi mostrando \"Servizio non raggiungibile\").",
            "Scheda BDO: la pagina ora scorre, non restano più tagliate le news in fondo quando sono tante; sotto i timer di reset/boss c'è scritto il nome vero della regione usata (es. \"Europa (PC)\"), non più \"quella scelta nel footer\".",
            "Footer \"Stato server\": senza chiave API il click apre direttamente Impostazioni (dove si inserisce la chiave) invece della scheda BDO.",
            "La finestra non si può più restringere al punto da nascondere il pulsante \"Impostazioni\" nel menù laterale.",
            "Impostazioni riorganizzate: pulsanti di dimensione normale invece che larghi quanto la finestra (affiancati dove ha senso, es. Importa/Esporta); \"Importa\"/\"Esporta\" hanno ora una sezione propria (\"Scambio dati con Excel\") spostata più in basso, sotto Backup.",
        ],
    },
    {
        "version": "2.2",
        "date": "25-09-2026",
        "notes": [
            "Aggiornamento automatico: quando c'è una nuova versione si può scegliere \"Installa ora\". Il programma fa una copia di sicurezza del database, scarica la versione, si aggiorna e si riavvia da solo, con una schermata con il logo e una barra di avanzamento. Se qualcosa non va, resta la versione precedente. In Impostazioni c'è il nuovo pulsante \"Controlla aggiornamenti\".",
            "Compleanni: nuovo campo nella scheda del membro (giorno e mese, anno facoltativo; il mese si scrive con completamento automatico) e nuova card in dashboard con i compleanni di oggi e dei prossimi 14 giorni, con l'età se l'anno è noto.",
            "Dashboard: le righe di oggi sono in grassetto verde scuro; in tutti i riquadri i giorni vicini sono scritti \"Oggi\", \"Domani\" e \"Ieri\" invece della data, con la prima parola di ogni riga in una colonna allineata.",
            "Ricostruisci storico: si può indicare \"Sconosciuta\" come data di un passaggio, si possono mettere due passaggi consecutivi nella stessa lista (con un avviso, ma senza blocco) e i passaggi si spostano su e giù; nuovo pulsante \"Ordina per data\". Anche la correzione di una voce dello storico permette la data sconosciuta.",
            "Modifica membro: titoli delle sezioni più in alto e più spazio agli elenchi dello storico movimenti e dello storico nomi.",
        ],
    },
    {
        "version": "2.1",
        "date": "24-09-2026",
        "notes": [
            "Modifica membro: nuovo Storico nomi (i cambi di Family Name si registrano da soli, e si possono aggiungere, correggere o eliminare a mano). La ricerca trova un membro anche con un nome che non usa più.",
            "Modifica membro: dati e storico affiancati in due colonne su finestre larghe; storico movimenti e storico nomi in riquadri separati, con righe numerate e colorate (verde ingresso, giallo ex membro, rosso ban, azzurro rientro).",
            "Modifica membro: pulsante \"Profilo BDO...\" con gilda e ruolo, personaggio principale, gear score, punti contributo ed energia.",
            "Dashboard: ora scheda iniziale, con logo, riquadri cliccabili per ogni scheda (evidenziati al passaggio del mouse) e azioni rapide; sotto, informazioni generali con ultimi ingressi, anniversari in gilda, top 5 nazioni e timer BDO.",
            "Statistiche: nuova sezione con i prossimi anniversari di ingresso in gilda.",
            "Scheda BDO: reset (giornaliero, settimanale, consegna imperiale...), ciclo giorno/notte e prossimi boss con conti alla rovescia, e confronto con la gilda in gioco (chi manca nel programma, chi risulta ex o bannato ma è ancora in gilda, chi non si trova in gioco).",
            "Piccole correzioni: righe dello storico sempre della stessa altezza; il controllo aggiornamenti riconosce le versioni scritte senza il terzo numero.",
        ],
    },
    {
        "version": "2.0.0",
        "date": "24-09-2026",
        "notes": [
            "Nuova Dashboard, ora scheda iniziale: un riquadro per ogni scheda (liste membri, statistiche, calendario, BDO, note, impostazioni) con un riassunto, e un click apre la scheda corrispondente.",
            "Azioni rapide in cima alla dashboard: aggiungi membro, nuovo evento, backup ora.",
            "Nei riquadri: ingressi/uscite/ban degli ultimi 30 giorni, ultimi movimenti, prossimi eventi e festività, stato del server BDO con manutenzione annunciata, anteprima delle note, ultimo backup.",
        ],
    },
    {
        "version": "1.11.0",
        "date": "24-09-2026",
        "notes": [
            "Scheda BDO: nuovo blocco con gli ultimi avvisi ufficiali (NA/EU), cliccabili, con le manutenzioni in evidenza.",
            "Se c'è una manutenzione già annunciata, la scheda ne mostra la data (l'orario preciso resta nella pagina dell'avviso).",
        ],
    },
    {
        "version": "1.10.1",
        "date": "24-09-2026",
        "notes": [
            "Nuovo pulsante \"Rimuovi chiave\" in Impostazioni: cancella la chiave API dal database (anche fisicamente dal file), utile prima di condividere il database.",
        ],
    },
    {
        "version": "1.10.0",
        "date": "24-09-2026",
        "notes": [
            "Stato dei server di Black Desert: in fondo alla finestra, a destra, compare online/in manutenzione della regione scelta (con il tempo rimasto), aggiornato ogni 5 minuti.",
            "Nuova scheda BDO con lo stato di tutte le regioni; ci si arriva anche cliccando sul footer.",
            "In Impostazioni si inserisce la propria chiave API di bdoalerts.net (salvata solo sul computer) e si sceglie la regione mostrata nel footer.",
        ],
    },
    {
        "version": "1.9.0",
        "date": "23-09-2026",
        "notes": [
            "Nuovo pulsante \"Ricostruisci storico...\" nella scheda di modifica membro: permette di inserire in un colpo solo tutti i passaggi già avvenuti (entrato, uscito, rientrato...) con le rispettive date, utile per ricostruire lo storico di chi era già nel database prima che venisse tracciato.",
            "Le date si possono ora anche scrivere a mano (formato gg-mm-aaaa) invece di scegliere solo dal calendarietto.",
        ],
    },
    {
        "version": "1.8.5",
        "date": "23-09-2026",
        "notes": [
            "Logo dell'intestazione ingrandito, era troppo piccolo su schermi larghi.",
        ],
    },
    {
        "version": "1.8.4",
        "date": "23-09-2026",
        "notes": [
            "Nuovo logo nell'intestazione delle liste: \"Night_Shade\" e \"Manager\" nello stesso stile decorato, invece di due font diversi uniti a mano.",
        ],
    },
    {
        "version": "1.8.3",
        "date": "23-09-2026",
        "notes": [
            "Testo \"Loading...\" della schermata di caricamento ora davvero centrato.",
        ],
    },
    {
        "version": "1.8.2",
        "date": "23-09-2026",
        "notes": [
            "Testo \"Loading...\" della schermata di caricamento spostato più in basso, con più spazio attorno.",
        ],
    },
    {
        "version": "1.8.1",
        "date": "23-09-2026",
        "notes": [
            "Nuova immagine per la schermata di caricamento, con il testo \"Loading...\" animato.",
        ],
    },
    {
        "version": "1.8.0",
        "date": "23-09-2026",
        "notes": [
            "All'avvio il programma controlla se è disponibile una versione più recente e, se sì, propone di aprire la pagina per scaricarla (mai in automatico).",
        ],
    },
    {
        "version": "1.7.1",
        "date": "23-09-2026",
        "notes": [
            "Colori disponibili per gli eventi del calendario: da 11 a 15 (aggiunti verde lime, verde acqua, indaco, magenta).",
        ],
    },
    {
        "version": "1.7.0",
        "date": "23-09-2026",
        "notes": [
            "Nuovo pulsante \"Storico modifiche (changelog)\" in Impostazioni: mostra l'elenco di tutte le versioni rilasciate e cosa è cambiato in ognuna.",
        ],
    },
    {
        "version": "1.6.0",
        "date": "23-09-2026",
        "notes": [
            "Le festività della Corea del Sud compaiono nel calendario, aggiornate da internet in sottofondo (senza rallentare l'avvio).",
        ],
    },
    {
        "version": "1.5.2",
        "date": "23-09-2026",
        "notes": [
            "Il pallino colorato degli eventi nel calendario è ora perfettamente tondo e centrato rispetto al testo.",
        ],
    },
    {
        "version": "1.5.1",
        "date": "23-09-2026",
        "notes": [
            "Testo degli eventi nel calendario più grande.",
            "Tolta la barra di selezione nativa di Windows che compariva accanto al giorno selezionato.",
        ],
    },
    {
        "version": "1.5.0",
        "date": "23-09-2026",
        "notes": [
            "Nel calendario si vede subito il titolo di ogni evento nella cella del giorno, con un pallino del colore dell'evento davanti.",
        ],
    },
    {
        "version": "1.4.0",
        "date": "23-09-2026",
        "notes": [
            "Nel calendario, la settimana e il giorno corrente sono evidenziati con un bordo colorato.",
            "Nuovo pulsante \"Oggi\" per tornare subito alla settimana corrente.",
        ],
    },
    {
        "version": "1.3.0",
        "date": "21-09-2026",
        "notes": [
            "Backup automatico giornaliero all'avvio (tiene le ultime 30 copie).",
            "Backup manuale su richiesta e ripristino da un backup precedente, da Impostazioni.",
            "Possibilità di salvare una seconda copia dei backup su un altro disco.",
        ],
    },
    {
        "version": "1.2.4",
        "date": "21-09-2026",
        "notes": [
            "Il riavvio dopo il cambio lingua non lascia più visibile per qualche secondo la finestra vecchia.",
        ],
    },
    {
        "version": "1.2.3",
        "date": "21-09-2026",
        "notes": [
            "Il form di aggiunta/modifica membro ora scorre invece di uscire dai bordi quando la finestra è piccola.",
        ],
    },
    {
        "version": "1.2.2",
        "date": "21-09-2026",
        "notes": [
            "Scritta \"Night_Shade\" del logo scontornata correttamente, senza lettere tagliate.",
        ],
    },
    {
        "version": "1.2.1",
        "date": "21-09-2026",
        "notes": [
            "La finestra si apre subito in primo piano invece di restare nascosta dietro le altre.",
        ],
    },
    {
        "version": "1.2.0",
        "date": "21-09-2026",
        "notes": [
            "Schermata di caricamento mostrata subito all'avvio, mentre il programma si prepara.",
        ],
    },
    {
        "version": "1.1.0",
        "date": "21-09-2026",
        "notes": [
            "Nel form di nuovo membro si può scegliere subito in quale lista inserirlo.",
        ],
    },
    {
        "version": "1.0.1",
        "date": "21-09-2026",
        "notes": [
            "La X per cancellare la ricerca resta visibile finché c'è testo nel campo.",
        ],
    },
    {
        "version": "1.0.0",
        "date": "21-09-2026",
        "notes": [
            "Numero di versione mostrato nel titolo della finestra e in Impostazioni.",
        ],
    },
]
