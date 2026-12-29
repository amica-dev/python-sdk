# coding: utf-8

"""
    Amica Cloud API

    L'Amica Cloud API fornisce accesso programmatico a tutti i dati aziendali gestiti da [Amica 20](https://gestionaleamica.com). Supporta il ciclo completo di documenti, fatture, magazzino, contabilità e anagrafiche. Per guide e documentazione completa, visitare [amica.dev](https://amica.dev/).  ## Autenticazione  Tutte le richieste API richiedono un token OAuth 2.0 Bearer valido, da includere nell'header `Authorization`:  ``` Authorization: Bearer <token> ```  ### Registra la tua app  Per integrare l'Amica Cloud API registra la tua applicazione sull'[**App Store di Amica**](https://apps.amica20.it). Al termine della registrazione ottieni una coppia di credenziali OAuth 2.0 — `client_id` e `client_secret` (il secret è mostrato **una sola volta**) — e scegli gli **scope** e il **flusso di autenticazione** desiderati.  ### Scegli il flusso  La scelta dipende da **come** la tua applicazione si autentica:  - C'è un **utente** che può accedere via browser (web app, SPA, app mobile)? → **Authorization Code con PKCE**. - È un **servizio headless** (backend, batch, integrazione server-to-server) di una **singola azienda**, senza un utente che effettua il login? → **Client Credentials**.  #### Authorization Code con PKCE  Consigliato per le app che operano per conto di un utente Amica ed è l'**unico flusso disponibile per le app pubblicate sul marketplace**. Una sola registrazione serve un numero qualsiasi di aziende: ogni utente autorizza la tua app per la propria azienda tramite la pagina di consenso dell'identity provider, e il token riceve automaticamente il contesto di quell'azienda. La tua app riceve un `code` da scambiare con un access token.  ``` GET  {identity-provider}/connect/authorize?response_type=code&client_id=<client_id>&redirect_uri=<redirect_uri>&scope=openid%20read%20write%20documenti&code_challenge=<challenge>&code_challenge_method=S256 POST {identity-provider}/connect/token      grant_type=authorization_code&code=<code>&code_verifier=<verifier>&client_id=<client_id>&client_secret=<client_secret>&redirect_uri=<redirect_uri> ```  #### Client Credentials  Per integrazioni **server-to-server** senza utente interattivo. Disponibile solo per le **app private**, non per quelle pubblicate sul marketplace. Un'app Client Credentials è **legata a una singola azienda** — quella dell'utente che la registra — e il token ne riceve automaticamente il contesto. Per servire un'azienda diversa serve una registrazione separata; se devi distribuire la stessa app a più aziende usa invece **Authorization Code**.  ``` POST {identity-provider}/connect/token Content-Type: application/x-www-form-urlencoded  grant_type=client_credentials&client_id=<client_id>&client_secret=<client_secret>&scope=comune read write documenti ```  > **Importante:** non includere lo scope `openid` (né `profile`/`email`) in questo flusso. `openid` attiva OpenID Connect — richiede un utente che effettua il login e l'emissione di un ID token — cosa che un flusso server-to-server non prevede: la richiesta viene rifiutata con l'errore `Client cannot request OpenID scopes in client credentials flow`. Indica solo gli scope di risorsa (`comune`, `magazzino`, `documenti`, `contabilita`, ed eventualmente `read`/`write`).  In entrambi i casi la risposta contiene l'`access_token` (JWT con `aud: amica-cloud`) da usare nelle chiamate successive finché non scade (`expires_in`), dopodiché va richiesto un nuovo token. Ogni token contiene uno o più **scope** che determinano le aree accessibili (vedi sotto). Dalla [API Reference](https://amica.dev) è possibile incollare un access token per provare gli endpoint direttamente dal browser.  ## Scope di autorizzazione  L'accesso agli endpoint è governato dagli scope presenti nel token OAuth:  | Scope | Descrizione | |-|-| | `comune` | Anagrafiche: contatti, indirizzi, nazioni, valute, modalità di pagamento, ecc. | | `magazzino` | Magazzino: articoli, listini, movimenti di magazzino, giacenze, distinte base. | | `contabilita` | Contabilità: registrazioni contabili, scadenze, castelletti IVA, fatture elettroniche XML. | | `documenti` | Documenti: fatture, note di credito, DDT, ordini, preventivi, proforma ed emissione. |  Una richiesta verso un endpoint non coperto dallo scope del token riceverà una risposta `403 Forbidden`.  ## Company ID  La maggior parte degli endpoint è relativa a una specifica azienda e segue il pattern:  ``` /api/v3/{companyId}/risorsa ```  Il `companyId` è l'identificativo univoco di ciascun database aziendale. Usare l'endpoint `GET /api/v3/config/Azienda` per ottenere l'elenco delle aziende disponibili.  ## Paginazione  Gli endpoint che restituiscono liste supportano la paginazione tramite query parameter:  | Parametro | Descrizione | |-|-| | `Skip` | Numero di elementi da saltare dall'inizio del set di risultati. | | `Take` | Numero di elementi da includere nella risposta. |  La risposta include due header:  | Header | Descrizione | |-|-| | `X-Read-TotalCount` | Numero totale di elementi che soddisfano il filtro corrente. | | `X-Read-Count` | Numero di elementi effettivamente restituiti nel body della risposta. |  ## Ordinamento e filtri  Gli endpoint lista accettano parametri aggiuntivi:  | Parametro | Descrizione | |-|-| | `Order` | Lista di proprietà per l'ordinamento, separate da virgola. Un segno meno (`-`) prima del nome indica ordine discendente. Es. `-RagioneSociale1,Citta`. | | `Filter` | Condizioni di ricerca: lista di espressioni separate da virgola, ciascuna formata da nome campo, operatore, valore ed eventuale connettore logico. Operatori: `$eq`, `$ne`, `$gt`, `$lt`, `$lte`, `$gte`, `$ct` (contiene), `$nct`, `$sw` (inizia con), `$ew` (finisce con). Connettori: `$and` (default, omissibile) e `$or`; le sotto-query si racchiudono tra `[]`. Es. `RagioneSociale1 $ct acme $or, Fido $gt 1000`. | | `SkipTotalCount` | Se `true`, l'header `X-Read-TotalCount` viene omesso dalla risposta: migliori prestazioni a scapito del conteggio totale. Default `false`. |  ## Espansione oggetti correlati  Gli endpoint singoli e lista supportano il parametro `Expand`. Quando fornito, gli oggetti correlati vengono inclusi inline nella risposta anziché restituiti come riferimenti. È possibile specificare espansioni multiple separate da virgola.  ## Gestione errori  L'API usa codici di stato HTTP standard e restituisce [RFC 7807](https://tools.ietf.org/html/rfc7807) Problem Details in caso di errore:  | Codice | Significato | |-|-| | `400` | Bad Request — validazione fallita o parametro obbligatorio mancante. | | `401` | Unauthorized — token mancante o scaduto. | | `403` | Forbidden — accesso negato (vedi sotto le possibili cause). | | `404` | Not Found — la risorsa richiesta non esiste. | | `409` | Conflict — conflitto di concorrenza. | | `422` | Unprocessable Entity — entità non processabile (es. token di concorrenza obsoleto). |  Un `403` può avere tre cause; nelle ultime due il campo `code` della risposta indica quale:  - il token non possiede lo scope richiesto dall'endpoint; - `code: cloud_not_active` — l'account lavora con una connessione locale e la Cloud API non espone i suoi dati. Per attivare il servizio cloud contatta l'assistenza, poi richiedi un nuovo token: lo stato del servizio è letto al rilascio del token; - `code: company_license_not_active` — la licenza dell'azienda indicata nel percorso è scaduta o non è attiva. Le altre aziende con licenza attiva restano accessibili.  Il motivo dell'errore è sempre nel campo `detail`. Ogni risposta di errore riporta inoltre `overridable`: quando vale `true`, l'errore di validazione è *forzabile* e basta ripetere la stessa richiesta aggiungendo `validationOverride=true` alla query string perché il servizio la accetti. È il caso delle anomalie formali su dati reali — la partita IVA di un fornitore estero, per esempio — che il cliente ha comunque bisogno di registrare.  ## Controllo della concorrenza  Le entità contengono una proprietà `ConcurrencyToken`. Quando si aggiorna un'entità tramite `PUT`, il token nel body della richiesta viene confrontato con il valore memorizzato. Se differiscono, viene restituito un `422 Unprocessable Entity`. Usare sempre l'ultimo token ricevuto da una risposta `GET` o `POST`. 

    The version of the OpenAPI document: 3.3.10
    Contact: assistenza@gestionaleamica.com
    Generated by OpenAPI Generator (https://openapi-generator.tech)

    Do not edit the class manually.
"""  # noqa: E501


import unittest

from amica_python_sdk.models.preferenze import Preferenze

class TestPreferenze(unittest.TestCase):
    """Preferenze unit test stubs"""

    def setUp(self):
        pass

    def tearDown(self):
        pass

    def make_instance(self, include_optional) -> Preferenze:
        """Test Preferenze
            include_optional is a boolean, when False only required
            params are included, when True both required and
            optional params are included """
        # uncomment below to create an instance of `Preferenze`
        """
        model = Preferenze()
        if include_optional:
            return Preferenze(
                id = 1,
                concurrency_token = 12345,
                ragione_sociale1 = 'La Mia Azienda S.r.l.',
                ragione_sociale2 = 'Divisione Commerciale',
                partita_iva = 'IT01234567890',
                registro_imprese = 'MI-1234567',
                codice_fiscale = '01234567890',
                codice_sia = 'ABC12',
                codice_rea = 'MI-1234567',
                persona_giuridica = True,
                data_nascita = datetime.datetime.strptime('2013-10-20 19:20:30.00', '%Y-%m-%d %H:%M:%S.%f'),
                localita_nascita = 'Milano',
                provincia_nascita = 'MI',
                sesso = 'M',
                attivita = 'Commercio al dettaglio',
                iva_esclusa = False,
                decimali_prezzo_unitario = 2,
                causale_produzione_componenti_id = 1,
                causale_produzione_composti_id = 1,
                causale_magazzino_vendita_id = 1,
                causale_magazzino_acquisto_id = 1,
                ricerca_articolo = amica_python_sdk.models.ricerca_articolo.RicercaArticolo(
                    id = 1, 
                    concurrency_token = 12345, 
                    vendite_campo1 = 'Codice', 
                    vendite_campo2 = 'Descrizione', 
                    vendite_campo3 = 'CodiceABarre', 
                    vendite_campo4 = 'CodiceFornitore', 
                    acquisti_campo1 = 'Codice', 
                    acquisti_campo2 = 'Descrizione', 
                    acquisti_campo3 = 'CodiceABarre', 
                    acquisti_campo4 = 'CodiceFornitore', ),
                data_speciale1 = '25/12',
                data_speciale2 = '15/08',
                giorni_extra_data_speciale1 = 3,
                giorni_extra_data_speciale2 = 5,
                pagato_manuale = False,
                causale_magazzino_merci_id = 1,
                magazzino_merci_id = 1,
                listino_merci_id = 1,
                modalita_pagamento_merci_id = 1,
                documenti_causale_iva_id = 1,
                documenti_magazzino_id = 1,
                documenti_listino_id = 1,
                e_mail = 'info@lamiaazienda.it',
                sito_web = 'https://www.lamiaazienda.it',
                anno_contabile = 2026,
                unit_di_misura = 'PZ',
                causale_pagamento_modello_cu = 'A',
                impostazioni_sdi = amica_python_sdk.models.impostazioni_sdi.ImpostazioniSdi(
                    id = 1, 
                    concurrency_token = 12345, 
                    api_key_sdi = 'a1b2c3d4-e5f6-7890-abcd-ef1234567890', 
                    ultimo_download_sdi = datetime.datetime.strptime('2013-10-20 19:20:30.00', '%Y-%m-%d %H:%M:%S.%f'), 
                    includi_pdf_sdi = True, 
                    abbina_articoli_sdi = True, ),
                tipo_bilancio = 'Analitico',
                periodo_iva = 'Mensile',
                liquidazione_iva = 'Competenza',
                modifica_registrazione_contabile_alla_emissione = False,
                ottimizza_emissione_ordini = True,
                aggiungi_anno_in_corso_al_numero_documento = True,
                consenti_cambio_manuale_stato_ddt = False,
                email_body = 'In allegato il documento richiesto. Cordiali saluti.',
                email_auto_send = False,
                auto_produzione = True,
                codice_destinatario = '0000000',
                pec = 'azienda@pec.it',
                modello_vendite_nota_debito_id = 1,
                modello_vendite_nota_credito_id = 1,
                modello_vendite_ricevuta_fiscale_id = 1,
                modello_vendite_fattura_professionista_id = 1,
                modello_vendite_fattura_differita_id = 1,
                modello_vendite_fattura_acconto_id = 1,
                modello_acquisti_fattura_accompagnatoria_id = 1,
                modello_vendite_fattura_accompagnaoria_id = 1,
                modello_acquisti_nota_debito_id = 1,
                modello_acquisti_nota_credito_id = 1,
                modello_acquisti_fattura_professionisti_id = 1,
                modello_acquisti_fattura_differita_id = 1,
                modello_acquisti_fattura_acconto_id = 1,
                sede_legale = amica_python_sdk.models.sede_legale.SedeLegale(
                    id = 1, 
                    concurrency_token = 12345, 
                    indirizzo = 'Via Roma 1', 
                    località = 'Milano', 
                    cap = '20100', 
                    provincia = 'MI', 
                    telefono1 = '02 1234567', 
                    telefono2 = '02 7654321', 
                    fax = '02 1234568', ),
                sede_operativa = amica_python_sdk.models.sede_operativa.SedeOperativa(
                    id = 1, 
                    concurrency_token = 12345, 
                    indirizzo = 'Via Torino 10', 
                    località = 'Torino', 
                    cap = '10100', 
                    provincia = 'TO', 
                    telefono1 = '011 1234567', 
                    telefono2 = '011 7654321', 
                    fax = '011 1234568', ),
                sede_altra = amica_python_sdk.models.sede_altra.SedeAltra(
                    id = 1, 
                    concurrency_token = 12345, 
                    indirizzo = 'Via Napoli 5', 
                    località = 'Napoli', 
                    cap = '80100', 
                    provincia = 'NA', 
                    telefono1 = '081 1234567', 
                    telefono2 = '081 7654321', 
                    fax = '081 1234568', )
            )
        else:
            return Preferenze(
        )
        """

    def testPreferenze(self):
        """Test Preferenze"""
        # inst_req_only = self.make_instance(include_optional=False)
        # inst_req_and_optional = self.make_instance(include_optional=True)

if __name__ == '__main__':
    unittest.main()
