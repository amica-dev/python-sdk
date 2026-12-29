# coding: utf-8

"""
    Amica Cloud API

    L'Amica Cloud API fornisce accesso programmatico a tutti i dati aziendali gestiti da [Amica 20](https://gestionaleamica.com). Supporta il ciclo completo di documenti, fatture, magazzino, contabilità e anagrafiche. Per guide e documentazione completa, visitare [amica.dev](https://amica.dev/).  ## Autenticazione  Tutte le richieste API richiedono un token OAuth 2.0 Bearer valido, da includere nell'header `Authorization`:  ``` Authorization: Bearer <token> ```  ### Registra la tua app  Per integrare l'Amica Cloud API registra la tua applicazione sull'[**App Store di Amica**](https://apps.amica20.it). Al termine della registrazione ottieni una coppia di credenziali OAuth 2.0 — `client_id` e `client_secret` (il secret è mostrato **una sola volta**) — e scegli gli **scope** e il **flusso di autenticazione** desiderati.  ### Scegli il flusso  La scelta dipende da **come** la tua applicazione si autentica:  - C'è un **utente** che può accedere via browser (web app, SPA, app mobile)? → **Authorization Code con PKCE**. - È un **servizio headless** (backend, batch, integrazione server-to-server) di una **singola azienda**, senza un utente che effettua il login? → **Client Credentials**.  #### Authorization Code con PKCE  Consigliato per le app che operano per conto di un utente Amica ed è l'**unico flusso disponibile per le app pubblicate sul marketplace**. Una sola registrazione serve un numero qualsiasi di aziende: ogni utente autorizza la tua app per la propria azienda tramite la pagina di consenso dell'identity provider, e il token riceve automaticamente il contesto di quell'azienda. La tua app riceve un `code` da scambiare con un access token.  ``` GET  {identity-provider}/connect/authorize?response_type=code&client_id=<client_id>&redirect_uri=<redirect_uri>&scope=openid%20read%20write%20documenti&code_challenge=<challenge>&code_challenge_method=S256 POST {identity-provider}/connect/token      grant_type=authorization_code&code=<code>&code_verifier=<verifier>&client_id=<client_id>&client_secret=<client_secret>&redirect_uri=<redirect_uri> ```  #### Client Credentials  Per integrazioni **server-to-server** senza utente interattivo. Disponibile solo per le **app private**, non per quelle pubblicate sul marketplace. Un'app Client Credentials è **legata a una singola azienda** — quella dell'utente che la registra — e il token ne riceve automaticamente il contesto. Per servire un'azienda diversa serve una registrazione separata; se devi distribuire la stessa app a più aziende usa invece **Authorization Code**.  ``` POST {identity-provider}/connect/token Content-Type: application/x-www-form-urlencoded  grant_type=client_credentials&client_id=<client_id>&client_secret=<client_secret>&scope=comune read write documenti ```  > **Importante:** non includere lo scope `openid` (né `profile`/`email`) in questo flusso. `openid` attiva OpenID Connect — richiede un utente che effettua il login e l'emissione di un ID token — cosa che un flusso server-to-server non prevede: la richiesta viene rifiutata con l'errore `Client cannot request OpenID scopes in client credentials flow`. Indica solo gli scope di risorsa (`comune`, `magazzino`, `documenti`, `contabilita`, ed eventualmente `read`/`write`).  In entrambi i casi la risposta contiene l'`access_token` (JWT con `aud: amica-cloud`) da usare nelle chiamate successive finché non scade (`expires_in`), dopodiché va richiesto un nuovo token. Ogni token contiene uno o più **scope** che determinano le aree accessibili (vedi sotto). Dalla [API Reference](https://amica.dev) è possibile incollare un access token per provare gli endpoint direttamente dal browser.  ## Scope di autorizzazione  L'accesso agli endpoint è governato dagli scope presenti nel token OAuth:  | Scope | Descrizione | |-|-| | `comune` | Anagrafiche: contatti, indirizzi, nazioni, valute, modalità di pagamento, ecc. | | `magazzino` | Magazzino: articoli, listini, movimenti di magazzino, giacenze, distinte base. | | `contabilita` | Contabilità: registrazioni contabili, scadenze, castelletti IVA, fatture elettroniche XML. | | `documenti` | Documenti: fatture, note di credito, DDT, ordini, preventivi, proforma ed emissione. |  Una richiesta verso un endpoint non coperto dallo scope del token riceverà una risposta `403 Forbidden`.  ## Company ID  La maggior parte degli endpoint è relativa a una specifica azienda e segue il pattern:  ``` /api/v3/{companyId}/risorsa ```  Il `companyId` è l'identificativo univoco di ciascun database aziendale. Usare l'endpoint `GET /api/v3/config/Azienda` per ottenere l'elenco delle aziende disponibili.  ## Paginazione  Gli endpoint che restituiscono liste supportano la paginazione tramite query parameter:  | Parametro | Descrizione | |-|-| | `Skip` | Numero di elementi da saltare dall'inizio del set di risultati. | | `Take` | Numero di elementi da includere nella risposta. |  La risposta include due header:  | Header | Descrizione | |-|-| | `X-Read-TotalCount` | Numero totale di elementi che soddisfano il filtro corrente. | | `X-Read-Count` | Numero di elementi effettivamente restituiti nel body della risposta. |  ## Ordinamento e filtri  Gli endpoint lista accettano parametri aggiuntivi:  | Parametro | Descrizione | |-|-| | `Order` | Lista di proprietà per l'ordinamento, separate da virgola. Un segno meno (`-`) prima del nome indica ordine discendente. Es. `-RagioneSociale1,Citta`. | | `Filter` | Condizioni di ricerca: lista di espressioni separate da virgola, ciascuna formata da nome campo, operatore, valore ed eventuale connettore logico. Operatori: `$eq`, `$ne`, `$gt`, `$lt`, `$lte`, `$gte`, `$ct` (contiene), `$nct`, `$sw` (inizia con), `$ew` (finisce con). Connettori: `$and` (default, omissibile) e `$or`; le sotto-query si racchiudono tra `[]`. Es. `RagioneSociale1 $ct acme $or, Fido $gt 1000`. | | `SkipTotalCount` | Se `true`, l'header `X-Read-TotalCount` viene omesso dalla risposta: migliori prestazioni a scapito del conteggio totale. Default `false`. |  ## Espansione oggetti correlati  Gli endpoint singoli e lista supportano il parametro `Expand`. Quando fornito, gli oggetti correlati vengono inclusi inline nella risposta anziché restituiti come riferimenti. È possibile specificare espansioni multiple separate da virgola.  ## Gestione errori  L'API usa codici di stato HTTP standard e restituisce [RFC 7807](https://tools.ietf.org/html/rfc7807) Problem Details in caso di errore:  | Codice | Significato | |-|-| | `400` | Bad Request — validazione fallita o parametro obbligatorio mancante. | | `401` | Unauthorized — token mancante o scaduto. | | `403` | Forbidden — accesso negato (vedi sotto le possibili cause). | | `404` | Not Found — la risorsa richiesta non esiste. | | `409` | Conflict — conflitto di concorrenza. | | `422` | Unprocessable Entity — entità non processabile (es. token di concorrenza obsoleto). |  Un `403` può avere tre cause; nelle ultime due il campo `code` della risposta indica quale:  - il token non possiede lo scope richiesto dall'endpoint; - `code: cloud_not_active` — l'account lavora con una connessione locale e la Cloud API non espone i suoi dati. Per attivare il servizio cloud contatta l'assistenza, poi richiedi un nuovo token: lo stato del servizio è letto al rilascio del token; - `code: company_license_not_active` — la licenza dell'azienda indicata nel percorso è scaduta o non è attiva. Le altre aziende con licenza attiva restano accessibili.  Il motivo dell'errore è sempre nel campo `detail`. Ogni risposta di errore riporta inoltre `overridable`: quando vale `true`, l'errore di validazione è *forzabile* e basta ripetere la stessa richiesta aggiungendo `validationOverride=true` alla query string perché il servizio la accetti. È il caso delle anomalie formali su dati reali — la partita IVA di un fornitore estero, per esempio — che il cliente ha comunque bisogno di registrare.  ## Controllo della concorrenza  Le entità contengono una proprietà `ConcurrencyToken`. Quando si aggiorna un'entità tramite `PUT`, il token nel body della richiesta viene confrontato con il valore memorizzato. Se differiscono, viene restituito un `422 Unprocessable Entity`. Usare sempre l'ultimo token ricevuto da una risposta `GET` o `POST`. 

    The version of the OpenAPI document: 3.3.10
    Contact: assistenza@gestionaleamica.com
    Generated by OpenAPI Generator (https://openapi-generator.tech)

    Do not edit the class manually.
"""  # noqa: E501


from __future__ import annotations
import pprint
import re  # noqa: F401
import json

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictFloat, StrictInt, StrictStr, field_validator
from typing import Any, ClassVar, Dict, List, Optional, Union
from typing_extensions import Annotated
from amica_python_sdk.models.anagrafica import Anagrafica
from amica_python_sdk.models.modalita_pagamento import ModalitaPagamento
from typing import Optional, Set
from typing_extensions import Self

class Scadenza(BaseModel):
    """
    Scadenza di pagamento.
    """ # noqa: E501
    id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco.")
    concurrency_token: Optional[StrictInt] = Field(default=None, description="Il token di concorrenza implementa il controllo di concorrenza ottimistica: a ogni operazione di aggiornamento o cancellazione il valore del token sul database viene confrontato con quello sull'entità. Se i valori coincidono, l'operazione viene eseguita; se differiscono, si assume che un altro utente abbia effettuato una scrittura nel frattempo e l'aggiornamento viene rifiutato.", alias="concurrencyToken")
    registrazione_contabile_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `RegistrazioneContabile`.", alias="registrazioneContabileId")
    registrazione_contabile: Optional[RegistrazioneContabile] = Field(default=None, alias="registrazioneContabile")
    anagrafica_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `Anagrafica`.", alias="anagraficaId")
    anagrafica: Optional[Anagrafica] = None
    documento_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `Documento`.", alias="documentoId")
    documento: Optional[Documento] = None
    modalita_pagamento_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `ModalitaPagamento`.", alias="modalitaPagamentoId")
    modalita_pagamento: Optional[ModalitaPagamento] = Field(default=None, alias="modalitaPagamento")
    pagata_manualmente: Optional[StrictBool] = Field(default=None, description="Indica se la scadenza è stata impostata manualmente come 'pagata'.", alias="pagataManualmente")
    pagata: Optional[StrictBool] = Field(default=None, description="Indica se la scadenza è pagata: `ImportoDaPagare`, arrotondato al centesimo, è zero.")
    data: Optional[datetime] = Field(default=None, description="Data di scadenza.")
    data_pagamento: Optional[datetime] = Field(default=None, description="Data di pagamento.", alias="dataPagamento")
    data_documento: Optional[datetime] = Field(default=None, description="Data del documento fiscale.", alias="dataDocumento")
    importo: Optional[Union[StrictFloat, StrictInt]] = Field(default=None, description="Importo della scadenza.")
    partita_anno: Optional[StrictInt] = Field(default=None, description="Anno della partita aperta.", alias="partitaAnno")
    partita_numero: Optional[StrictInt] = Field(default=None, description="Numero della partita aperta.", alias="partitaNumero")
    note: Optional[StrictStr] = Field(default=None, description="Note.")
    descrizione: Optional[StrictStr] = Field(default=None, description="Descrizione.")
    documento_numero_parte_numerica: Optional[StrictInt] = Field(default=None, description="Numero documento, la parte numerica (es. 99).", alias="documentoNumeroParteNumerica")
    documento_numero_parte_testo: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=40)]] = Field(default=None, description="Numero documento, la parte alfanumerica (es. \"bis\")", alias="documentoNumeroParteTesto")
    documento_numero: Optional[StrictStr] = Field(default=None, description="Numero documento, es. \"99/bis\". Il documento deve essere già salvato sul sistema.", alias="documentoNumero")
    tipo_scadenza: Optional[StrictStr] = Field(default=None, description="Tipo di scadenza.", alias="tipoScadenza")
    importo_pagato: Optional[Union[StrictFloat, StrictInt]] = Field(default=None, description="L'importo già pagato della scadenza.", alias="importoPagato")
    importo_da_pagare: Optional[Union[StrictFloat, StrictInt]] = Field(default=None, description="Rimanenza che risulta ancora da pagare, arrotondata al centesimo come nel client Windows.", alias="importoDaPagare")
    __properties: ClassVar[List[str]] = ["id", "concurrencyToken", "registrazioneContabileId", "registrazioneContabile", "anagraficaId", "anagrafica", "documentoId", "documento", "modalitaPagamentoId", "modalitaPagamento", "pagataManualmente", "pagata", "data", "dataPagamento", "dataDocumento", "importo", "partitaAnno", "partitaNumero", "note", "descrizione", "documentoNumeroParteNumerica", "documentoNumeroParteTesto", "documentoNumero", "tipoScadenza", "importoPagato", "importoDaPagare"]

    @field_validator('tipo_scadenza')
    def tipo_scadenza_validate_enum(cls, value):
        """Validates the enum"""
        if value is None:
            return value

        if value not in set(['IncassoCliente', 'PagamentoCliente', 'IncassoFornitore', 'PagamentoFornitore']):
            raise ValueError("must be one of enum values ('IncassoCliente', 'PagamentoCliente', 'IncassoFornitore', 'PagamentoFornitore')")
        return value

    model_config = ConfigDict(
        populate_by_name=True,
        validate_assignment=True,
        protected_namespaces=(),
    )


    def to_str(self) -> str:
        """Returns the string representation of the model using alias"""
        return pprint.pformat(self.model_dump(by_alias=True))

    def to_json(self) -> str:
        """Returns the JSON representation of the model using alias"""
        # TODO: pydantic v2: use .model_dump_json(by_alias=True, exclude_unset=True) instead
        return json.dumps(self.to_dict())

    @classmethod
    def from_json(cls, json_str: str) -> Optional[Self]:
        """Create an instance of Scadenza from a JSON string"""
        return cls.from_dict(json.loads(json_str))

    def to_dict(self) -> Dict[str, Any]:
        """Return the dictionary representation of the model using alias.

        This has the following differences from calling pydantic's
        `self.model_dump(by_alias=True)`:

        * `None` is only added to the output dict for nullable fields that
          were set at model initialization. Other fields with value `None`
          are ignored.
        * OpenAPI `readOnly` fields are excluded.
        * OpenAPI `readOnly` fields are excluded.
        """
        excluded_fields: Set[str] = set([
            "pagata",
            "importo_da_pagare",
        ])

        _dict = self.model_dump(
            by_alias=True,
            exclude=excluded_fields,
            exclude_none=True,
        )
        # override the default output from pydantic by calling `to_dict()` of registrazione_contabile
        if self.registrazione_contabile:
            _dict['registrazioneContabile'] = self.registrazione_contabile.to_dict()
        # override the default output from pydantic by calling `to_dict()` of anagrafica
        if self.anagrafica:
            _dict['anagrafica'] = self.anagrafica.to_dict()
        # override the default output from pydantic by calling `to_dict()` of documento
        if self.documento:
            _dict['documento'] = self.documento.to_dict()
        # override the default output from pydantic by calling `to_dict()` of modalita_pagamento
        if self.modalita_pagamento:
            _dict['modalitaPagamento'] = self.modalita_pagamento.to_dict()
        # set to None if registrazione_contabile_id (nullable) is None
        # and model_fields_set contains the field
        if self.registrazione_contabile_id is None and "registrazione_contabile_id" in self.model_fields_set:
            _dict['registrazioneContabileId'] = None

        # set to None if anagrafica_id (nullable) is None
        # and model_fields_set contains the field
        if self.anagrafica_id is None and "anagrafica_id" in self.model_fields_set:
            _dict['anagraficaId'] = None

        # set to None if documento_id (nullable) is None
        # and model_fields_set contains the field
        if self.documento_id is None and "documento_id" in self.model_fields_set:
            _dict['documentoId'] = None

        # set to None if modalita_pagamento_id (nullable) is None
        # and model_fields_set contains the field
        if self.modalita_pagamento_id is None and "modalita_pagamento_id" in self.model_fields_set:
            _dict['modalitaPagamentoId'] = None

        # set to None if data_pagamento (nullable) is None
        # and model_fields_set contains the field
        if self.data_pagamento is None and "data_pagamento" in self.model_fields_set:
            _dict['dataPagamento'] = None

        # set to None if data_documento (nullable) is None
        # and model_fields_set contains the field
        if self.data_documento is None and "data_documento" in self.model_fields_set:
            _dict['dataDocumento'] = None

        # set to None if partita_anno (nullable) is None
        # and model_fields_set contains the field
        if self.partita_anno is None and "partita_anno" in self.model_fields_set:
            _dict['partitaAnno'] = None

        # set to None if partita_numero (nullable) is None
        # and model_fields_set contains the field
        if self.partita_numero is None and "partita_numero" in self.model_fields_set:
            _dict['partitaNumero'] = None

        # set to None if note (nullable) is None
        # and model_fields_set contains the field
        if self.note is None and "note" in self.model_fields_set:
            _dict['note'] = None

        # set to None if descrizione (nullable) is None
        # and model_fields_set contains the field
        if self.descrizione is None and "descrizione" in self.model_fields_set:
            _dict['descrizione'] = None

        # set to None if documento_numero_parte_numerica (nullable) is None
        # and model_fields_set contains the field
        if self.documento_numero_parte_numerica is None and "documento_numero_parte_numerica" in self.model_fields_set:
            _dict['documentoNumeroParteNumerica'] = None

        # set to None if documento_numero_parte_testo (nullable) is None
        # and model_fields_set contains the field
        if self.documento_numero_parte_testo is None and "documento_numero_parte_testo" in self.model_fields_set:
            _dict['documentoNumeroParteTesto'] = None

        # set to None if documento_numero (nullable) is None
        # and model_fields_set contains the field
        if self.documento_numero is None and "documento_numero" in self.model_fields_set:
            _dict['documentoNumero'] = None

        return _dict

    @classmethod
    def from_dict(cls, obj: Optional[Dict[str, Any]]) -> Optional[Self]:
        """Create an instance of Scadenza from a dict"""
        if obj is None:
            return None

        if not isinstance(obj, dict):
            return cls.model_validate(obj)

        _obj = cls.model_validate({
            "id": obj.get("id"),
            "concurrencyToken": obj.get("concurrencyToken"),
            "registrazioneContabileId": obj.get("registrazioneContabileId"),
            "registrazioneContabile": RegistrazioneContabile.from_dict(obj["registrazioneContabile"]) if obj.get("registrazioneContabile") is not None else None,
            "anagraficaId": obj.get("anagraficaId"),
            "anagrafica": Anagrafica.from_dict(obj["anagrafica"]) if obj.get("anagrafica") is not None else None,
            "documentoId": obj.get("documentoId"),
            "documento": Documento.from_dict(obj["documento"]) if obj.get("documento") is not None else None,
            "modalitaPagamentoId": obj.get("modalitaPagamentoId"),
            "modalitaPagamento": ModalitaPagamento.from_dict(obj["modalitaPagamento"]) if obj.get("modalitaPagamento") is not None else None,
            "pagataManualmente": obj.get("pagataManualmente"),
            "pagata": obj.get("pagata"),
            "data": obj.get("data"),
            "dataPagamento": obj.get("dataPagamento"),
            "dataDocumento": obj.get("dataDocumento"),
            "importo": obj.get("importo"),
            "partitaAnno": obj.get("partitaAnno"),
            "partitaNumero": obj.get("partitaNumero"),
            "note": obj.get("note"),
            "descrizione": obj.get("descrizione"),
            "documentoNumeroParteNumerica": obj.get("documentoNumeroParteNumerica"),
            "documentoNumeroParteTesto": obj.get("documentoNumeroParteTesto"),
            "documentoNumero": obj.get("documentoNumero"),
            "tipoScadenza": obj.get("tipoScadenza"),
            "importoPagato": obj.get("importoPagato"),
            "importoDaPagare": obj.get("importoDaPagare")
        })
        return _obj

from amica_python_sdk.models.documento import Documento
from amica_python_sdk.models.registrazione_contabile import RegistrazioneContabile
# TODO: Rewrite to not use raise_errors
Scadenza.model_rebuild(raise_errors=False)

