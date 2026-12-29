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
from amica_python_sdk.models.articolo import Articolo
from amica_python_sdk.models.causale_iva import CausaleIva
from amica_python_sdk.models.prezzo import Prezzo
from amica_python_sdk.models.taglia import Taglia
from typing import Optional, Set
from typing_extensions import Self

class MovimentoMerceRiga(BaseModel):
    """
    Riga di un movimento di magazzino.
    """ # noqa: E501
    id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco.")
    concurrency_token: Optional[StrictInt] = Field(default=None, description="Il token di concorrenza implementa il controllo di concorrenza ottimistica: a ogni operazione di aggiornamento o cancellazione il valore del token sul database viene confrontato con quello sull'entità. Se i valori coincidono, l'operazione viene eseguita; se differiscono, si assume che un altro utente abbia effettuato una scrittura nel frattempo e l'aggiornamento viene rifiutato.", alias="concurrencyToken")
    movimento_merce_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `MovimentoMerce`.", alias="movimentoMerceId")
    movimento_merce: Optional[MovimentoMerce] = Field(default=None, alias="movimentoMerce")
    articolo_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `Articolo`.", alias="articoloId")
    articolo: Optional[Articolo] = None
    listino_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `Listino`.", alias="listinoId")
    magazzino_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `Magazzino`.", alias="magazzinoId")
    prezzo_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `Prezzo`.", alias="prezzoId")
    prezzo: Optional[Prezzo] = None
    causale_iva_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `CausaleIva`.", alias="causaleIvaId")
    causale_iva: Optional[CausaleIva] = Field(default=None, alias="causaleIva")
    taglia_id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco di `Taglia`.", alias="tagliaId")
    taglia: Optional[Taglia] = None
    quantit: Optional[Union[StrictFloat, StrictInt]] = Field(default=None, description="Quantità movimentata.", alias="quantità")
    prezzo_netto: Optional[Union[StrictFloat, StrictInt]] = Field(default=None, description="Prezzo applicato, al netto dell'IVA.", alias="prezzoNetto")
    prezzo_ivato: Optional[Union[StrictFloat, StrictInt]] = Field(default=None, description="Prezzo applicato, IVA inclusa.", alias="prezzoIvato")
    colore: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=20)]] = Field(default=None, description="Colore.")
    identificativo: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=20)]] = Field(default=None, description="Numero di serie o altro identificativo del prodotto.")
    identificativo_esteso: Optional[StrictStr] = Field(default=None, description="Identificativo esteso del prodotto.", alias="identificativoEsteso")
    data: Optional[datetime] = Field(default=None, description="Data di scadenza, produzione, fine garanzia o altro.")
    __properties: ClassVar[List[str]] = ["id", "concurrencyToken", "movimentoMerceId", "movimentoMerce", "articoloId", "articolo", "listinoId", "magazzinoId", "prezzoId", "prezzo", "causaleIvaId", "causaleIva", "tagliaId", "taglia", "quantità", "prezzoNetto", "prezzoIvato", "colore", "identificativo", "identificativoEsteso", "data"]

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
        """Create an instance of MovimentoMerceRiga from a JSON string"""
        return cls.from_dict(json.loads(json_str))

    def to_dict(self) -> Dict[str, Any]:
        """Return the dictionary representation of the model using alias.

        This has the following differences from calling pydantic's
        `self.model_dump(by_alias=True)`:

        * `None` is only added to the output dict for nullable fields that
          were set at model initialization. Other fields with value `None`
          are ignored.
        """
        excluded_fields: Set[str] = set([
        ])

        _dict = self.model_dump(
            by_alias=True,
            exclude=excluded_fields,
            exclude_none=True,
        )
        # override the default output from pydantic by calling `to_dict()` of movimento_merce
        if self.movimento_merce:
            _dict['movimentoMerce'] = self.movimento_merce.to_dict()
        # override the default output from pydantic by calling `to_dict()` of articolo
        if self.articolo:
            _dict['articolo'] = self.articolo.to_dict()
        # override the default output from pydantic by calling `to_dict()` of prezzo
        if self.prezzo:
            _dict['prezzo'] = self.prezzo.to_dict()
        # override the default output from pydantic by calling `to_dict()` of causale_iva
        if self.causale_iva:
            _dict['causaleIva'] = self.causale_iva.to_dict()
        # override the default output from pydantic by calling `to_dict()` of taglia
        if self.taglia:
            _dict['taglia'] = self.taglia.to_dict()
        # set to None if listino_id (nullable) is None
        # and model_fields_set contains the field
        if self.listino_id is None and "listino_id" in self.model_fields_set:
            _dict['listinoId'] = None

        # set to None if prezzo_id (nullable) is None
        # and model_fields_set contains the field
        if self.prezzo_id is None and "prezzo_id" in self.model_fields_set:
            _dict['prezzoId'] = None

        # set to None if causale_iva_id (nullable) is None
        # and model_fields_set contains the field
        if self.causale_iva_id is None and "causale_iva_id" in self.model_fields_set:
            _dict['causaleIvaId'] = None

        # set to None if taglia_id (nullable) is None
        # and model_fields_set contains the field
        if self.taglia_id is None and "taglia_id" in self.model_fields_set:
            _dict['tagliaId'] = None

        # set to None if colore (nullable) is None
        # and model_fields_set contains the field
        if self.colore is None and "colore" in self.model_fields_set:
            _dict['colore'] = None

        # set to None if identificativo (nullable) is None
        # and model_fields_set contains the field
        if self.identificativo is None and "identificativo" in self.model_fields_set:
            _dict['identificativo'] = None

        # set to None if identificativo_esteso (nullable) is None
        # and model_fields_set contains the field
        if self.identificativo_esteso is None and "identificativo_esteso" in self.model_fields_set:
            _dict['identificativoEsteso'] = None

        # set to None if data (nullable) is None
        # and model_fields_set contains the field
        if self.data is None and "data" in self.model_fields_set:
            _dict['data'] = None

        return _dict

    @classmethod
    def from_dict(cls, obj: Optional[Dict[str, Any]]) -> Optional[Self]:
        """Create an instance of MovimentoMerceRiga from a dict"""
        if obj is None:
            return None

        if not isinstance(obj, dict):
            return cls.model_validate(obj)

        _obj = cls.model_validate({
            "id": obj.get("id"),
            "concurrencyToken": obj.get("concurrencyToken"),
            "movimentoMerceId": obj.get("movimentoMerceId"),
            "movimentoMerce": MovimentoMerce.from_dict(obj["movimentoMerce"]) if obj.get("movimentoMerce") is not None else None,
            "articoloId": obj.get("articoloId"),
            "articolo": Articolo.from_dict(obj["articolo"]) if obj.get("articolo") is not None else None,
            "listinoId": obj.get("listinoId"),
            "magazzinoId": obj.get("magazzinoId"),
            "prezzoId": obj.get("prezzoId"),
            "prezzo": Prezzo.from_dict(obj["prezzo"]) if obj.get("prezzo") is not None else None,
            "causaleIvaId": obj.get("causaleIvaId"),
            "causaleIva": CausaleIva.from_dict(obj["causaleIva"]) if obj.get("causaleIva") is not None else None,
            "tagliaId": obj.get("tagliaId"),
            "taglia": Taglia.from_dict(obj["taglia"]) if obj.get("taglia") is not None else None,
            "quantità": obj.get("quantità"),
            "prezzoNetto": obj.get("prezzoNetto"),
            "prezzoIvato": obj.get("prezzoIvato"),
            "colore": obj.get("colore"),
            "identificativo": obj.get("identificativo"),
            "identificativoEsteso": obj.get("identificativoEsteso"),
            "data": obj.get("data")
        })
        return _obj

from amica_python_sdk.models.movimento_merce import MovimentoMerce
# TODO: Rewrite to not use raise_errors
MovimentoMerceRiga.model_rebuild(raise_errors=False)

