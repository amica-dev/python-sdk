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

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, field_validator
from typing import Any, ClassVar, Dict, List, Optional
from typing_extensions import Annotated
from typing import Optional, Set
from typing_extensions import Self

class RisorsaFinanziaria(BaseModel):
    """
    Risorsa finanziaria.
    """ # noqa: E501
    id: Optional[StrictInt] = Field(default=None, description="Identificativo univoco.")
    concurrency_token: Optional[StrictInt] = Field(default=None, description="Il token di concorrenza implementa il controllo di concorrenza ottimistica: a ogni operazione di aggiornamento o cancellazione il valore del token sul database viene confrontato con quello sull'entità. Se i valori coincidono, l'operazione viene eseguita; se differiscono, si assume che un altro utente abbia effettuato una scrittura nel frattempo e l'aggiornamento viene rifiutato.", alias="concurrencyToken")
    nome: Annotated[str, Field(min_length=0, strict=True, max_length=60)] = Field(description="Nome o descrizione.")
    indirizzo: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=60)]] = Field(default=None, description="Indirizzo.")
    localit: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=60)]] = Field(default=None, description="Città, comune o altra denominazione di località.", alias="località")
    cap: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=8)]] = Field(default=None, description="CAP o codice di zona.")
    provincia: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=3)]] = Field(default=None, description="Provincia o denominazione dell'area.")
    telefono1: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=25)]] = Field(default=None, description="Numero di telefono principale.")
    telefono2: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=25)]] = Field(default=None, description="Numero di telefono secondario.")
    fax: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=25)]] = Field(default=None, description="Numero di fax.")
    contatto1_nome: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=60)]] = Field(default=None, description="Nome del contatto.", alias="contatto1Nome")
    contatto1_incarico: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=40)]] = Field(default=None, description="Qualifica o ruolo del contatto.", alias="contatto1Incarico")
    contatto1_telefono1: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=25)]] = Field(default=None, description="Telefono principale del contatto.", alias="contatto1Telefono1")
    contatto1_telefono2: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=25)]] = Field(default=None, description="Telefono secondario del contatto.", alias="contatto1Telefono2")
    contatto1_e_mail: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=50)]] = Field(default=None, description="Email del contatto.", alias="contatto1EMail")
    contatto2_nome: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=60)]] = Field(default=None, description="Nome del contatto secondario.", alias="contatto2Nome")
    contatto2_incarico: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=40)]] = Field(default=None, description="Qualifica o ruolo del contatto secondario.", alias="contatto2Incarico")
    contatto2_telefono1: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=25)]] = Field(default=None, description="Numero di telefono del contatto secondario.", alias="contatto2Telefono1")
    contatto2_telefono2: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=25)]] = Field(default=None, description="Numero di telefono alternativo del contatto secondario.", alias="contatto2Telefono2")
    contatto2_e_mail: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=50)]] = Field(default=None, description="Email del contatto secondario.", alias="contatto2EMail")
    codice_abi: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=10)]] = Field(default=None, description="Codice ABI.", alias="codiceAbi")
    codice_cab: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=10)]] = Field(default=None, description="Codice CAB.", alias="codiceCab")
    conto_corrente: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=20)]] = Field(default=None, description="Numero di conto corrente.", alias="contoCorrente")
    codice_cin: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=1)]] = Field(default=None, description="Codice CIN.", alias="codiceCin")
    codice_cin_eur: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=2)]] = Field(default=None, description="CIN EUR.", alias="codiceCinEur")
    codice_cin_paese: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=2)]] = Field(default=None, description="Codice CIN della nazione.", alias="codiceCinPaese")
    codice_swift: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=15)]] = Field(default=None, description="Codice SWIFT.", alias="codiceSwift")
    codice_iban: Optional[Annotated[str, Field(min_length=0, strict=True, max_length=34)]] = Field(default=None, description="Codice IBAN.", alias="codiceIban")
    web: Optional[StrictStr] = Field(default=None, description="Sito web.")
    tipologia: Optional[StrictStr] = Field(default=None, description="Tipologia di risorsa finanziaria.")
    __properties: ClassVar[List[str]] = ["id", "concurrencyToken", "nome", "indirizzo", "località", "cap", "provincia", "telefono1", "telefono2", "fax", "contatto1Nome", "contatto1Incarico", "contatto1Telefono1", "contatto1Telefono2", "contatto1EMail", "contatto2Nome", "contatto2Incarico", "contatto2Telefono1", "contatto2Telefono2", "contatto2EMail", "codiceAbi", "codiceCab", "contoCorrente", "codiceCin", "codiceCinEur", "codiceCinPaese", "codiceSwift", "codiceIban", "web", "tipologia"]

    @field_validator('tipologia')
    def tipologia_validate_enum(cls, value):
        """Validates the enum"""
        if value is None:
            return value

        if value not in set(['Banca', 'Cassa', 'CartaCredito', 'Altro']):
            raise ValueError("must be one of enum values ('Banca', 'Cassa', 'CartaCredito', 'Altro')")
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
        """Create an instance of RisorsaFinanziaria from a JSON string"""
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
        # set to None if indirizzo (nullable) is None
        # and model_fields_set contains the field
        if self.indirizzo is None and "indirizzo" in self.model_fields_set:
            _dict['indirizzo'] = None

        # set to None if localit (nullable) is None
        # and model_fields_set contains the field
        if self.localit is None and "localit" in self.model_fields_set:
            _dict['località'] = None

        # set to None if cap (nullable) is None
        # and model_fields_set contains the field
        if self.cap is None and "cap" in self.model_fields_set:
            _dict['cap'] = None

        # set to None if provincia (nullable) is None
        # and model_fields_set contains the field
        if self.provincia is None and "provincia" in self.model_fields_set:
            _dict['provincia'] = None

        # set to None if telefono1 (nullable) is None
        # and model_fields_set contains the field
        if self.telefono1 is None and "telefono1" in self.model_fields_set:
            _dict['telefono1'] = None

        # set to None if telefono2 (nullable) is None
        # and model_fields_set contains the field
        if self.telefono2 is None and "telefono2" in self.model_fields_set:
            _dict['telefono2'] = None

        # set to None if fax (nullable) is None
        # and model_fields_set contains the field
        if self.fax is None and "fax" in self.model_fields_set:
            _dict['fax'] = None

        # set to None if contatto1_nome (nullable) is None
        # and model_fields_set contains the field
        if self.contatto1_nome is None and "contatto1_nome" in self.model_fields_set:
            _dict['contatto1Nome'] = None

        # set to None if contatto1_incarico (nullable) is None
        # and model_fields_set contains the field
        if self.contatto1_incarico is None and "contatto1_incarico" in self.model_fields_set:
            _dict['contatto1Incarico'] = None

        # set to None if contatto1_telefono1 (nullable) is None
        # and model_fields_set contains the field
        if self.contatto1_telefono1 is None and "contatto1_telefono1" in self.model_fields_set:
            _dict['contatto1Telefono1'] = None

        # set to None if contatto1_telefono2 (nullable) is None
        # and model_fields_set contains the field
        if self.contatto1_telefono2 is None and "contatto1_telefono2" in self.model_fields_set:
            _dict['contatto1Telefono2'] = None

        # set to None if contatto1_e_mail (nullable) is None
        # and model_fields_set contains the field
        if self.contatto1_e_mail is None and "contatto1_e_mail" in self.model_fields_set:
            _dict['contatto1EMail'] = None

        # set to None if contatto2_nome (nullable) is None
        # and model_fields_set contains the field
        if self.contatto2_nome is None and "contatto2_nome" in self.model_fields_set:
            _dict['contatto2Nome'] = None

        # set to None if contatto2_incarico (nullable) is None
        # and model_fields_set contains the field
        if self.contatto2_incarico is None and "contatto2_incarico" in self.model_fields_set:
            _dict['contatto2Incarico'] = None

        # set to None if contatto2_telefono1 (nullable) is None
        # and model_fields_set contains the field
        if self.contatto2_telefono1 is None and "contatto2_telefono1" in self.model_fields_set:
            _dict['contatto2Telefono1'] = None

        # set to None if contatto2_telefono2 (nullable) is None
        # and model_fields_set contains the field
        if self.contatto2_telefono2 is None and "contatto2_telefono2" in self.model_fields_set:
            _dict['contatto2Telefono2'] = None

        # set to None if contatto2_e_mail (nullable) is None
        # and model_fields_set contains the field
        if self.contatto2_e_mail is None and "contatto2_e_mail" in self.model_fields_set:
            _dict['contatto2EMail'] = None

        # set to None if codice_abi (nullable) is None
        # and model_fields_set contains the field
        if self.codice_abi is None and "codice_abi" in self.model_fields_set:
            _dict['codiceAbi'] = None

        # set to None if codice_cab (nullable) is None
        # and model_fields_set contains the field
        if self.codice_cab is None and "codice_cab" in self.model_fields_set:
            _dict['codiceCab'] = None

        # set to None if conto_corrente (nullable) is None
        # and model_fields_set contains the field
        if self.conto_corrente is None and "conto_corrente" in self.model_fields_set:
            _dict['contoCorrente'] = None

        # set to None if codice_cin (nullable) is None
        # and model_fields_set contains the field
        if self.codice_cin is None and "codice_cin" in self.model_fields_set:
            _dict['codiceCin'] = None

        # set to None if codice_cin_eur (nullable) is None
        # and model_fields_set contains the field
        if self.codice_cin_eur is None and "codice_cin_eur" in self.model_fields_set:
            _dict['codiceCinEur'] = None

        # set to None if codice_cin_paese (nullable) is None
        # and model_fields_set contains the field
        if self.codice_cin_paese is None and "codice_cin_paese" in self.model_fields_set:
            _dict['codiceCinPaese'] = None

        # set to None if codice_swift (nullable) is None
        # and model_fields_set contains the field
        if self.codice_swift is None and "codice_swift" in self.model_fields_set:
            _dict['codiceSwift'] = None

        # set to None if codice_iban (nullable) is None
        # and model_fields_set contains the field
        if self.codice_iban is None and "codice_iban" in self.model_fields_set:
            _dict['codiceIban'] = None

        # set to None if web (nullable) is None
        # and model_fields_set contains the field
        if self.web is None and "web" in self.model_fields_set:
            _dict['web'] = None

        return _dict

    @classmethod
    def from_dict(cls, obj: Optional[Dict[str, Any]]) -> Optional[Self]:
        """Create an instance of RisorsaFinanziaria from a dict"""
        if obj is None:
            return None

        if not isinstance(obj, dict):
            return cls.model_validate(obj)

        _obj = cls.model_validate({
            "id": obj.get("id"),
            "concurrencyToken": obj.get("concurrencyToken"),
            "nome": obj.get("nome"),
            "indirizzo": obj.get("indirizzo"),
            "località": obj.get("località"),
            "cap": obj.get("cap"),
            "provincia": obj.get("provincia"),
            "telefono1": obj.get("telefono1"),
            "telefono2": obj.get("telefono2"),
            "fax": obj.get("fax"),
            "contatto1Nome": obj.get("contatto1Nome"),
            "contatto1Incarico": obj.get("contatto1Incarico"),
            "contatto1Telefono1": obj.get("contatto1Telefono1"),
            "contatto1Telefono2": obj.get("contatto1Telefono2"),
            "contatto1EMail": obj.get("contatto1EMail"),
            "contatto2Nome": obj.get("contatto2Nome"),
            "contatto2Incarico": obj.get("contatto2Incarico"),
            "contatto2Telefono1": obj.get("contatto2Telefono1"),
            "contatto2Telefono2": obj.get("contatto2Telefono2"),
            "contatto2EMail": obj.get("contatto2EMail"),
            "codiceAbi": obj.get("codiceAbi"),
            "codiceCab": obj.get("codiceCab"),
            "contoCorrente": obj.get("contoCorrente"),
            "codiceCin": obj.get("codiceCin"),
            "codiceCinEur": obj.get("codiceCinEur"),
            "codiceCinPaese": obj.get("codiceCinPaese"),
            "codiceSwift": obj.get("codiceSwift"),
            "codiceIban": obj.get("codiceIban"),
            "web": obj.get("web"),
            "tipologia": obj.get("tipologia")
        })
        return _obj


