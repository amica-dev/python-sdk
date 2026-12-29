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
from pydantic import BaseModel, ConfigDict, Field, StrictFloat, StrictInt, StrictStr
from typing import Any, ClassVar, Dict, List, Optional, Union
from typing_extensions import Annotated
from amica_python_sdk.models.categoria_anagrafica import CategoriaAnagrafica
from amica_python_sdk.models.causale_iva import CausaleIva
from amica_python_sdk.models.pagamento import Pagamento
from typing import Optional, Set
from typing_extensions import Self

class SchedaFornitore(BaseModel):
    """
    Impostazioni e informazioni di acquisto di un'`Anagrafica`.
    """ # noqa: E501
    id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco.")
    concurrency_token: Optional[StrictInt] = Field(default=None, description="Il token di concorrenza implementa il controllo di concorrenza ottimistica: a ogni operazione di aggiornamento o cancellazione il valore del token sul database viene confrontato con quello sull'entità. Se i valori coincidono, l'operazione viene eseguita; se differiscono, si assume che un altro utente abbia effettuato una scrittura nel frattempo e l'aggiornamento viene rifiutato.", alias="concurrencyToken")
    anagrafica_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `Anagrafica`.", alias="anagraficaId")
    pagamento_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `Pagamento`.", alias="pagamentoId")
    pagamento: Optional[Pagamento] = None
    listino_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `Listino`.", alias="listinoId")
    listino: Optional[Listino] = None
    capo_area_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `CapoArea`.", alias="capoAreaId")
    capo_area: Optional[Anagrafica] = Field(default=None, alias="capoArea")
    categoria_anagrafica_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `CategoriaAnagrafica`.", alias="categoriaAnagraficaId")
    categoria_anagrafica: Optional[CategoriaAnagrafica] = Field(default=None, alias="categoriaAnagrafica")
    causale_iva_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `CausaleIva`.", alias="causaleIvaId")
    causale_iva: Optional[CausaleIva] = Field(default=None, alias="causaleIva")
    fatturato_anno_corrente: Optional[Union[StrictFloat, StrictInt]] = Field(default=None, description="Fatturato realizzato nell'anno corrente.", alias="fatturatoAnnoCorrente")
    numero_fatture_anno_corrente: Optional[StrictInt] = Field(default=None, description="Numero di fatture ricevute nell'anno corrente.", alias="numeroFattureAnnoCorrente")
    insoluti_anno_corrente: Optional[Union[StrictFloat, StrictInt]] = Field(default=None, description="Importo insoluto nell'anno corrente.", alias="insolutiAnnoCorrente")
    numero_insoluti_anno_corrente: Optional[StrictInt] = Field(default=None, description="Numero di insoluti nell'anno corrente.", alias="numeroInsolutiAnnoCorrente")
    fatturato_anno_precedente: Optional[Union[StrictFloat, StrictInt]] = Field(default=None, description="Fatturato realizzato nell'anno precedente.", alias="fatturatoAnnoPrecedente")
    numero_fatture_anno_precedente: Optional[StrictInt] = Field(default=None, description="Numero di fatture emesse nell'anno precedente.", alias="numeroFattureAnnoPrecedente")
    insoluti_anno_precedente: Optional[Union[StrictFloat, StrictInt]] = Field(default=None, description="Importo insoluto nell'anno precedente.", alias="insolutiAnnoPrecedente")
    numero_insoluti_anno_precedente: Optional[StrictInt] = Field(default=None, description="Numero di insoluti verificatisi nell'anno precedente.", alias="numeroInsolutiAnnoPrecedente")
    data_ultima_fattura: Optional[datetime] = Field(default=None, description="Data dell'ultima fattura.", alias="dataUltimaFattura")
    data_ultimo_pagamento: Optional[datetime] = Field(default=None, description="Data dell'ultimo pagamento.", alias="dataUltimoPagamento")
    data_ultimo_insoluto: Optional[datetime] = Field(default=None, description="Data dell'ultimo insoluto.", alias="dataUltimoInsoluto")
    conto_raw: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=25)]] = Field(default=None, description="Numero di conto, in formato grezzo (es. \"  100   20\"). Sono ammessi fino a cinque livelli.", alias="contoRaw")
    conto: Optional[StrictStr] = Field(default=None, description="Numero di conto, in formato leggibile (es. \"100.20\").")
    iscrizione_ruolo: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=12)]] = Field(default=None, description="Numero di iscrizione a ruolo.", alias="iscrizioneRuolo")
    enasarco: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=12)]] = Field(default=None, description="Numero di registrazione Enasarco.")
    __properties: ClassVar[List[str]] = ["id", "concurrencyToken", "anagraficaId", "pagamentoId", "pagamento", "listinoId", "listino", "capoAreaId", "capoArea", "categoriaAnagraficaId", "categoriaAnagrafica", "causaleIvaId", "causaleIva", "fatturatoAnnoCorrente", "numeroFattureAnnoCorrente", "insolutiAnnoCorrente", "numeroInsolutiAnnoCorrente", "fatturatoAnnoPrecedente", "numeroFattureAnnoPrecedente", "insolutiAnnoPrecedente", "numeroInsolutiAnnoPrecedente", "dataUltimaFattura", "dataUltimoPagamento", "dataUltimoInsoluto", "contoRaw", "conto", "iscrizioneRuolo", "enasarco"]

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
        """Create an instance of SchedaFornitore from a JSON string"""
        return cls.from_dict(json.loads(json_str))

    def to_dict(self) -> Dict[str, Any]:
        """Return the dictionary representation of the model using alias.

        This has the following differences from calling pydantic's
        `self.model_dump(by_alias=True)`:

        * `None` is only added to the output dict for nullable fields that
          were set at model initialization. Other fields with value `None`
          are ignored.
        * OpenAPI `readOnly` fields are excluded.
        """
        excluded_fields: Set[str] = set([
            "conto",
        ])

        _dict = self.model_dump(
            by_alias=True,
            exclude=excluded_fields,
            exclude_none=True,
        )
        # override the default output from pydantic by calling `to_dict()` of pagamento
        if self.pagamento:
            _dict['pagamento'] = self.pagamento.to_dict()
        # override the default output from pydantic by calling `to_dict()` of listino
        if self.listino:
            _dict['listino'] = self.listino.to_dict()
        # override the default output from pydantic by calling `to_dict()` of capo_area
        if self.capo_area:
            _dict['capoArea'] = self.capo_area.to_dict()
        # override the default output from pydantic by calling `to_dict()` of categoria_anagrafica
        if self.categoria_anagrafica:
            _dict['categoriaAnagrafica'] = self.categoria_anagrafica.to_dict()
        # override the default output from pydantic by calling `to_dict()` of causale_iva
        if self.causale_iva:
            _dict['causaleIva'] = self.causale_iva.to_dict()
        # set to None if anagrafica_id (nullable) is None
        # and model_fields_set contains the field
        if self.anagrafica_id is None and "anagrafica_id" in self.model_fields_set:
            _dict['anagraficaId'] = None

        # set to None if pagamento_id (nullable) is None
        # and model_fields_set contains the field
        if self.pagamento_id is None and "pagamento_id" in self.model_fields_set:
            _dict['pagamentoId'] = None

        # set to None if listino_id (nullable) is None
        # and model_fields_set contains the field
        if self.listino_id is None and "listino_id" in self.model_fields_set:
            _dict['listinoId'] = None

        # set to None if capo_area_id (nullable) is None
        # and model_fields_set contains the field
        if self.capo_area_id is None and "capo_area_id" in self.model_fields_set:
            _dict['capoAreaId'] = None

        # set to None if categoria_anagrafica_id (nullable) is None
        # and model_fields_set contains the field
        if self.categoria_anagrafica_id is None and "categoria_anagrafica_id" in self.model_fields_set:
            _dict['categoriaAnagraficaId'] = None

        # set to None if causale_iva_id (nullable) is None
        # and model_fields_set contains the field
        if self.causale_iva_id is None and "causale_iva_id" in self.model_fields_set:
            _dict['causaleIvaId'] = None

        # set to None if data_ultima_fattura (nullable) is None
        # and model_fields_set contains the field
        if self.data_ultima_fattura is None and "data_ultima_fattura" in self.model_fields_set:
            _dict['dataUltimaFattura'] = None

        # set to None if data_ultimo_pagamento (nullable) is None
        # and model_fields_set contains the field
        if self.data_ultimo_pagamento is None and "data_ultimo_pagamento" in self.model_fields_set:
            _dict['dataUltimoPagamento'] = None

        # set to None if data_ultimo_insoluto (nullable) is None
        # and model_fields_set contains the field
        if self.data_ultimo_insoluto is None and "data_ultimo_insoluto" in self.model_fields_set:
            _dict['dataUltimoInsoluto'] = None

        # set to None if conto_raw (nullable) is None
        # and model_fields_set contains the field
        if self.conto_raw is None and "conto_raw" in self.model_fields_set:
            _dict['contoRaw'] = None

        # set to None if conto (nullable) is None
        # and model_fields_set contains the field
        if self.conto is None and "conto" in self.model_fields_set:
            _dict['conto'] = None

        # set to None if iscrizione_ruolo (nullable) is None
        # and model_fields_set contains the field
        if self.iscrizione_ruolo is None and "iscrizione_ruolo" in self.model_fields_set:
            _dict['iscrizioneRuolo'] = None

        # set to None if enasarco (nullable) is None
        # and model_fields_set contains the field
        if self.enasarco is None and "enasarco" in self.model_fields_set:
            _dict['enasarco'] = None

        return _dict

    @classmethod
    def from_dict(cls, obj: Optional[Dict[str, Any]]) -> Optional[Self]:
        """Create an instance of SchedaFornitore from a dict"""
        if obj is None:
            return None

        if not isinstance(obj, dict):
            return cls.model_validate(obj)

        _obj = cls.model_validate({
            "id": obj.get("id"),
            "concurrencyToken": obj.get("concurrencyToken"),
            "anagraficaId": obj.get("anagraficaId"),
            "pagamentoId": obj.get("pagamentoId"),
            "pagamento": Pagamento.from_dict(obj["pagamento"]) if obj.get("pagamento") is not None else None,
            "listinoId": obj.get("listinoId"),
            "listino": Listino.from_dict(obj["listino"]) if obj.get("listino") is not None else None,
            "capoAreaId": obj.get("capoAreaId"),
            "capoArea": Anagrafica.from_dict(obj["capoArea"]) if obj.get("capoArea") is not None else None,
            "categoriaAnagraficaId": obj.get("categoriaAnagraficaId"),
            "categoriaAnagrafica": CategoriaAnagrafica.from_dict(obj["categoriaAnagrafica"]) if obj.get("categoriaAnagrafica") is not None else None,
            "causaleIvaId": obj.get("causaleIvaId"),
            "causaleIva": CausaleIva.from_dict(obj["causaleIva"]) if obj.get("causaleIva") is not None else None,
            "fatturatoAnnoCorrente": obj.get("fatturatoAnnoCorrente"),
            "numeroFattureAnnoCorrente": obj.get("numeroFattureAnnoCorrente"),
            "insolutiAnnoCorrente": obj.get("insolutiAnnoCorrente"),
            "numeroInsolutiAnnoCorrente": obj.get("numeroInsolutiAnnoCorrente"),
            "fatturatoAnnoPrecedente": obj.get("fatturatoAnnoPrecedente"),
            "numeroFattureAnnoPrecedente": obj.get("numeroFattureAnnoPrecedente"),
            "insolutiAnnoPrecedente": obj.get("insolutiAnnoPrecedente"),
            "numeroInsolutiAnnoPrecedente": obj.get("numeroInsolutiAnnoPrecedente"),
            "dataUltimaFattura": obj.get("dataUltimaFattura"),
            "dataUltimoPagamento": obj.get("dataUltimoPagamento"),
            "dataUltimoInsoluto": obj.get("dataUltimoInsoluto"),
            "contoRaw": obj.get("contoRaw"),
            "conto": obj.get("conto"),
            "iscrizioneRuolo": obj.get("iscrizioneRuolo"),
            "enasarco": obj.get("enasarco")
        })
        return _obj

from amica_python_sdk.models.anagrafica import Anagrafica
from amica_python_sdk.models.listino import Listino
# TODO: Rewrite to not use raise_errors
SchedaFornitore.model_rebuild(raise_errors=False)

