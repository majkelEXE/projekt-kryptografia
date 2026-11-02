# Projekt grupowego podpisywania dokumentów

Ten plik opisuje wspólne ustalenia dotyczące aplikacji. Ma odpowiedzieć na cztery pytania:

1. Co właściwie budujemy?
2. Gdzie znajdują się klucze i do czego służy każdy z nich?
3. Jakie dane przesyłają między sobą aplikacje i serwer?
4. Jak krok po kroku wyglądają wszystkie najważniejsze scenariusze?

> **Stan projektu:** działa już lokalny mechanizm `generate → sign → verify`: generowanie klucza
> ECDSA, podział przez SSS, rekonstrukcja, podpis i weryfikacja. Serwer, GUI, JWT, WebSocket,
> koperty ECDH i szyfrowanie danych lokalnych są na razie projektem integracji.

## 1. Projekt w skrócie

Kilku członków grupy ma wspólnie podpisywać dokumenty. Żaden z nich nie przechowuje całego
klucza prywatnego grupy. Każdy dostaje tylko jeden **udział** tego klucza.

Dla grupy `k z n`:

-   `n` oznacza liczbę wszystkich udziałów;
-   `k` oznacza minimalną liczbę udziałów potrzebnych do podpisania;
-   mniej niż `k` udziałów nie wystarcza do odtworzenia klucza;
-   przykładowo w grupie `3 z 5` dowolne trzy poprawne udziały pozwalają podpisać dokument.

Pełny przebieg podpisu wygląda tak:

```text
inicjator wybiera dokument
        ↓
serwer przekazuje prośbę członkom grupy
        ↓
członkowie oglądają dokument i zatwierdzają albo odrzucają
        ↓
zatwierdzający wysyłają zaszyfrowane udziały do inicjatora
        ↓
inicjator zbiera k udziałów i chwilowo odtwarza klucz grupy
        ↓
aplikacja podpisuje dokument i usuwa klucz z pamięci
        ↓
powstaje osobny plik podpisu .sig
```

Serwer organizuje cały proces, ale nie dostaje udziałów ani klucza grupy w jawnej postaci.

## 2. Role i granice zaufania

### Członek grupy

-   ma zwykłe konto użytkownika;
-   ma lokalny klucz tożsamości;
-   przechowuje lokalnie po jednym udziale dla każdej swojej grupy;
-   może rozpocząć podpis, zatwierdzić prośbę, odrzucić ją i zweryfikować gotowy podpis.

### Administrator

-   tworzy konta i grupy;
-   na swoim komputerze generuje klucz grupy i dzieli go na udziały;
-   wysyła każdy udział w osobnej zaszyfrowanej kopercie;
-   nie należy do grup podpisujących, nie dostaje udziału i nie podpisuje dokumentów;
-   nie potrzebuje stałego klucza tożsamości, ponieważ tylko wysyła koperty, a ich nie odbiera.

### Serwer

-   loguje użytkowników i sprawdza ich uprawnienia;
-   przechowuje grupy, dokumenty, statusy próśb, podpisy i zaszyfrowane koperty;
-   przekazuje dane przez REST;
-   przez WebSocket wysyła tylko krótkie powiadomienia typu „odśwież listę”;
-   widzi metadane procesu, ale nie powinien znać treści udziałów ani klucza prywatnego grupy.

### Ważne założenie

Ufamy serwerowi w kwestii kont, ról, nadawców wiadomości i przypisania kluczy publicznych
do użytkowników. Szyfrowanie kopert ukrywa ich treść przed serwerem, ale samo nie potwierdza
tożsamości nadawcy. Tożsamość nadawcy wynika z zalogowanej sesji JWT.

## 3. Wszystkie klucze i sekrety

Nazwy są podobne, ale każdy element ma inne zadanie.

| Element                           | Zastosowanie                                      | Gdzie znajduje się sekret                                                                     |
| --------------------------------- | ------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| **Klucz grupy ECDSA P-256**       | Podpisywanie dokumentów                           | W całości tylko chwilowo w RAM-ie admina podczas tworzenia grupy i inicjatora podczas podpisu |
| **Udział SSS**                    | Odtworzenie klucza grupy po zebraniu `k` udziałów | Zaszyfrowany lokalnie na komputerze właściciela; podczas wysyłki wewnątrz koperty             |
| **Klucz tożsamości członka ECDH** | Odbieranie zaszyfrowanych kopert                  | Część prywatna zaszyfrowana lokalnie; część publiczna na serwerze                             |
| **Klucz efemeryczny ECDH**        | Zaszyfrowanie jednej koperty                      | Część prywatna tylko chwilowo w RAM-ie nadawcy; część publiczna w kopercie                    |
| **Klucz lokalny AES-256**         | Szyfrowanie klucza tożsamości i udziałów na dysku | Wyliczany z hasła lokalnego; nie jest zapisywany                                              |
| **Sekret JWT**                    | Podpisywanie tokenów logowania                    | Tylko w konfiguracji serwera                                                                  |
| **Hash hasła logowania**          | Sprawdzenie hasła przy logowaniu                  | W bazie serwera; to hash Argon2id, a nie klucz szyfrujący                                     |

### 3.1. Klucz grupy

To para ECDSA na krzywej P-256:

-   **klucz prywatny** podpisuje dokumenty;
-   **klucz publiczny** sprawdza podpisy.

Klucz prywatny nie jest normalnie zapisywany w całości. Po wygenerowaniu jego liczba prywatna
jest dzielona przez Shamir Secret Sharing na `n` udziałów. Podczas podpisu `k` udziałów
odtwarza tę liczbę tylko na czas wykonania operacji ECDSA.

Klucz publiczny nie jest tajny. Znajduje się:

-   w bazie serwera przy grupie;
-   opcjonalnie w wyeksportowanym pliku `.pem`;
-   u inicjatora, aby po rekonstrukcji sprawdzić, czy odtworzono właściwy klucz.

`key_id` grupy to fingerprint SHA-256 jej klucza publicznego. Udziały tej samej grupy mają
ten sam `key_id`.

### 3.2. Udział SSS

Udział jest punktem `(x, y)` wraz z metadanymi:

```text
threshold, field, key_id, curve, version
```

Jeden udział nie jest „kawałkiem pliku”, który można ręcznie skleić z innymi. Rekonstrukcja
odbywa się przez interpolację w odpowiednim ciele liczbowym. Dla ECDSA używamy modułu
równego rzędowi grupy krzywej, a nie modułu pola współrzędnych krzywej.

Sam JSON udziału jest tajny. Obecny kod demonstracyjny zapisuje go jawnie, ale docelowa
aplikacja nie może tego robić.

### 3.3. Klucz tożsamości członka

Każdy członek ma jedną stałą parę kluczy używaną do odbierania kopert:

-   prywatny klucz pozostaje na jego komputerze;
-   publiczny klucz jest przypisany do konta na serwerze.

Ten klucz nie podpisuje dokumentów. Nie jest też udziałem klucza grupy.

Docelowa krzywa ECDH wymaga jeszcze ostatecznego wyboru: **X25519 albo P-256**. W całym
systemie trzeba używać jednego ustalonego wariantu i zapisać jego nazwę w wersji formatu
koperty.

### 3.4. Klucz efemeryczny

Nadawca generuje nową parę ECDH dla każdej pojedynczej koperty. Prywatna część jest używana
raz i nie trafia na dysk ani na serwer. Publiczna część `eph_pub` jest dołączona do koperty,
bo odbiorca potrzebuje jej do wyliczenia wspólnego sekretu.

### 3.5. Hasło i klucz lokalny

Hasło lokalne chroni dane na komputerze członka. Nie jest tym samym co hasło logowania.
Nigdy nie trafia do serwera.

> **Członek tworzy jedno hasło lokalne tylko raz — po pierwszym zalogowaniu na swoim
> komputerze.** To samo hasło chroni jego prywatny klucz tożsamości oraz wszystkie obecne
> i przyszłe udziały ze wszystkich grup. Przy odbieraniu udziału lub zatwierdzaniu dokumentu
> użytkownik jedynie wpisuje istniejące hasło; nie tworzy nowego.

Każdy członek ma więc dokładnie dwa hasła:

1. **Hasło logowania** — serwer sprawdza je podczas logowania i na tej podstawie wydaje JWT.
2. **Hasło lokalne** — aplikacja zapisuje je tylko w pamięci na czas operacji i używa lokalnie do:
   - pierwszego zabezpieczenia prywatnego klucza tożsamości;
   - otwierania pobranej koperty z udziałem;
   - odszyfrowania udziału zapisanego na komputerze;
   - wysłania udziału podczas zatwierdzania dokumentu;
   - otwierania udziałów otrzymanych przez inicjatora podpisu.

Samo pobranie koperty z serwera wymaga zalogowanej sesji JWT. Hasło lokalne jest potrzebne
dopiero do otwarcia koperty i **nigdy nie jest wysyłane do serwera**.

```text
hasło lokalne + losowa sól
        ↓ Argon2id albo scrypt
klucz AES-256
        ↓ AES-GCM
zaszyfrowany plik lokalny
```

Sól i nonce zapisujemy jawnie obok szyfrogramu. Nie są sekretami. AES-GCM wykrywa również
modyfikację zaszyfrowanego pliku.

### 3.6. JWT i hasło logowania

Po poprawnym logowaniu serwer wystawia krótko żyjący token JWT podpisany swoim sekretem
HMAC-SHA256. Klient wysyła token przy każdym żądaniu REST i przy otwieraniu WebSocketu.

JWT mówi serwerowi, **kto wykonuje akcję**. Nie szyfruje ani hasła, ani danych. Dlatego
połączenie klient–serwer powinno używać HTTPS/WSS.

## 4. Gdzie znajdują się dane

### Na komputerze członka

```text
QSettings:
  adres serwera

zaszyfrowany plik tożsamości:
  prywatny klucz ECDH
  sól KDF
  nonce AES-GCM

zaszyfrowany plik dla każdej grupy:
  udział SSS
  identyfikator grupy i key_id
  sól KDF
  nonce AES-GCM
```

### Na serwerze

```text
konta i hashe haseł
role użytkowników
publiczne klucze tożsamości członków
grupy, członkowie, progi k z n
publiczne klucze grup
dokumenty oczekujące na podpis
decyzje członków i statusy próśb
zaszyfrowane koperty
gotowe podpisy
dziennik zdarzeń
```

### Czego serwer nie powinien mieć

-   haseł w postaci jawnej;
-   hasła lokalnego ani klucza wyliczonego z tego hasła;
-   prywatnych kluczy tożsamości;
-   jawnych udziałów;
-   pełnego klucza prywatnego grupy.

## 5. Koperta: co jest zaszyfrowane, a co jawne

Koperta służy wyłącznie do przesłania udziału. Korzystamy z ECDH, HKDF-SHA256
i AES-256-GCM.

**Koperta jako całość nie jest zaszyfrowana.** Zaszyfrowany jest tylko udział SSS znajdujący
się w polu `ciphertext`. Pozostałe pola są jawne, ponieważ odbiorca potrzebuje ich do
wyliczenia klucza i odszyfrowania udziału.

Minimalny format koperty przesyłanej jako JSON:

```json
{
    "version": 1,
    "algorithm": "ECDH-HKDF-SHA256-AES-256-GCM",
    "eph_pub": "<jawny klucz publiczny w base64>",
    "salt": "<jawna sól HKDF w base64>",
    "nonce": "<jawny nonce AES-GCM w base64>",
    "ciphertext": "<zaszyfrowany udział i tag GCM w base64>"
}
```

Serwer tworzy w bazie wpis zawierający tę kopertę oraz jawne metadane: `sender_id`,
`recipient_id`, typ koperty, identyfikator grupy i ewentualny identyfikator prośby.
`sender_id` bierze z zalogowanej sesji JWT, zamiast ufać wartości podanej przez klienta.

Te metadane są również używane jako AAD w AES-GCM. AAD nie jest zaszyfrowane, ale jest
objęte kontrolą integralności. Dzięki temu zmiana odbiorcy, grupy lub identyfikatora prośby
spowoduje błąd podczas otwierania koperty.

### 5.1. Tworzenie koperty

Przykład: Anna wysyła udział Bartkowi.

```text
1. Anna pobiera publiczny klucz tożsamości Bartka.
2. Generuje jednorazową parę: eph_private + eph_pub.
3. ECDH(eph_private, publiczny_Bartka) daje wspólny sekret.
4. HKDF-SHA256(wspólny sekret, sól, ustalone info) daje klucz AES-256.
5. AES-GCM szyfruje zserializowany udział i uwierzytelnia AAD.
6. Anna usuwa referencję do eph_private.
7. Wysyła kopertę do serwera.
```

### 5.2. Otwieranie koperty

```text
1. Bartek pobiera swoją kopertę.
2. Podaje swoje hasło lokalne i odblokowuje nim prywatny klucz tożsamości.
3. ECDH(prywatny_Bartka, eph_pub) daje ten sam wspólny sekret.
4. HKDF-SHA256 z tymi samymi parametrami daje ten sam klucz AES-256.
5. AES-GCM sprawdza AAD i odszyfrowuje udział.
6. Aplikacja sprawdza format, group_id, key_id, próg i krzywą udziału.
```

### 5.3. Co koperta zapewnia

-   serwer i osoby postronne nie widzą treści udziału;
-   zmiana nonce, szyfrogramu albo AAD zostanie wykryta przez AES-GCM;
-   kopertę może odszyfrować posiadacz prywatnego klucza odbiorcy.

### 5.4. Czego koperta nie zapewnia

-   nie ukrywa metadanych: kto, komu, kiedy i w jakiej grupie coś wysłał;
-   nie potwierdza kryptograficznie nadawcy, bo używa anonimowego klucza efemerycznego;
-   nie chroni starych kopert po późniejszym wycieku prywatnego klucza odbiorcy;
-   nie chroni przed złośliwym serwerem, który podmieni publiczny klucz odbiorcy.

Ostatnie ryzyko można ograniczyć przez pokazywanie użytkownikom fingerprintów kluczy
tożsamości i porównanie ich poza aplikacją.

## 6. Zasady komunikacji

### REST

REST przenosi wszystkie dane i wykonuje wszystkie akcje: logowanie, pobieranie list,
wysyłanie dokumentów, kopert, decyzji oraz podpisów. Dane muszą najpierw trafić do bazy,
a dopiero później serwer może wysłać powiadomienie.

### WebSocket

WebSocket nie przenosi dokumentów, udziałów ani kopert. Przekazuje tylko zdarzenia:

```text
share_available
sign_request_new
sign_request_approval
sign_request_rejected
sign_request_completed
sign_request_cancelled
user_online
user_offline
```

Po zdarzeniu klient wykonuje zwykły `GET` i pobiera aktualny stan. Dzięki temu utrata
powiadomienia niczego nie niszczy.

### Autoryzacja

Serwer sprawdza dla każdego żądania:

-   czy JWT jest poprawny i nie wygasł;
-   czy konto ma właściwą rolę;
-   czy użytkownik należy do danej grupy;
-   czy kopertę pobiera jej adresat;
-   czy odpowiedź dotyczy aktywnej prośby;
-   czy użytkownik nie odpowiedział już wcześniej;
-   czy podpis przesyła inicjator danej prośby.

Klient nie jest źródłem prawdy w sprawie uprawnień. Ukrycie przycisku w GUI nie zastępuje
kontroli po stronie serwera.

## 7. Scenariusze krok po kroku

### 7.1. Konfiguracja adresu serwera

1. Użytkownik wpisuje IP i port, np. `192.168.1.100:8000`.
2. Aplikacja zapisuje adres w `QSettings`.
3. Klient sprawdza połączenie z serwerem.
4. Przy kolejnych uruchomieniach adres jest uzupełniany automatycznie.

### 7.2. Logowanie

1. Klient wysyła login i hasło przez `POST /auth/login`.
2. Serwer porównuje hasło z hashem Argon2id.
3. Serwer zwraca JWT oraz podstawowe dane konta.
4. Klient pobiera `GET /me` i otwiera zakładki odpowiednie dla roli.
5. Klient otwiera WebSocket uwierzytelniony JWT.
6. Niepoprawne dane kończą się błędem bez ujawniania, czy istnieje dany login.

### 7.3. Pierwsze logowanie członka na jego komputerze

Klucz tożsamości powstaje **po pierwszym poprawnym zalogowaniu członka**, ale tylko wtedy,
gdy ani aplikacja, ani konto na serwerze nie mają jeszcze jego klucza:

1. Członek poprawnie loguje się loginem i hasłem.
2. Aplikacja nie znajduje lokalnego klucza tożsamości.
3. Serwer potwierdza, że konto nie ma jeszcze zarejestrowanego klucza publicznego.
4. Użytkownik **jednorazowo** ustawia hasło lokalne dla tego komputera.
5. Klient generuje jedną parę ECDH.
6. Prywatny klucz szyfruje lokalnie kluczem wyliczonym z hasła.
7. Publiczny klucz wysyła przez `PUT /me/public-key`.
8. Serwer przypisuje go do konta.

Od tej chwili obowiązuje zasada **jedno konto członka = jeden komputer = jedna para kluczy
tożsamości**. Jeżeli członek zaloguje się na innym komputerze, aplikacja nie znajdzie klucza
lokalnego, ale serwer będzie już miał klucz publiczny. W takiej sytuacji aplikacja **nie
generuje nowej pary**, tylko wyświetla komunikat, że konto jest powiązane z innym urządzeniem.

Admin pomija cały ten proces. Ewentualna zmiana urządzenia lub klucza członka musi mieć
osobną, świadomą procedurę, ponieważ nowy klucz nie otworzy starych kopert.

### 7.4. Zwykłe kolejne logowanie członka

1. Członek loguje się hasłem do serwera.
2. Aplikacja znajduje lokalny klucz tożsamości.
3. Nie wysyła nowego klucza publicznego.
4. Hasło lokalne jest potrzebne dopiero przy otwieraniu udziału lub koperty.
5. Klient pobiera grupy i prośby, więc zobaczy również dane zapisane podczas jego nieobecności.

### 7.5. Utworzenie grupy

1. Admin wybiera nazwę, `n` członków i próg `k`.
2. GUI pozwala wybrać tylko członków z zarejestrowanym kluczem tożsamości.
3. Serwer sprawdza `1 ≤ k ≤ n` i odrzuca konto admina na liście członków.
4. `POST /groups` tworzy grupę ze statusem `preparing`.

### 7.6. Wygenerowanie i dystrybucja udziałów

1. Aplikacja admina generuje parę ECDSA P-256.
2. Liczy fingerprint publicznego klucza grupy jako `key_id`.
3. Dzieli prywatną liczbę klucza na `n` udziałów z progiem `k`.
4. Pobiera publiczny klucz tożsamości każdego członka.
5. Każdy udział zamyka w osobnej kopercie przeznaczonej dla konkretnej osoby.
6. `POST /groups/{id}/distribution` wysyła publiczny klucz grupy i wszystkie koperty.
7. Serwer zapisuje całość atomowo: albo przyjmuje pełny zestaw, albo nic.
8. Admin usuwa referencje do prywatnego klucza grupy i jawnych udziałów.
9. Serwer powiadamia dostępnych członków zdarzeniem `share_available`.

Admin jest w tym momencie zaufanym dealerem: chwilowo zna cały klucz i wszystkie udziały.

### 7.7. Odebranie udziału grupy

1. Członek widzi grupę ze statusem „udział czeka”.
2. Pobiera kopertę przez `GET /groups/{id}/my-share`.
3. Podaje hasło lokalne i odblokowuje prywatny klucz tożsamości.
4. Otwiera kopertę i sprawdza metadane udziału.
5. Zapisuje udział lokalnie w postaci zaszyfrowanej.
6. Dopiero po udanym zapisie wysyła `POST /groups/{id}/shares/ack`.
7. Serwer usuwa kopertę i oznacza udział jako odebrany.
8. Po wszystkich potwierdzeniach grupa ma status `active`.

Jeśli zapis lokalny się nie uda, klient nie wysyła potwierdzenia i może pobrać kopertę ponownie.

### 7.8. Rozpoczęcie podpisu

1. Inicjator wybiera aktywną grupę i plik.
2. Aplikacja wczytuje dokładne bajty pliku i liczy SHA-256.
3. Inicjator podaje hasło lokalne, żeby potwierdzić dostęp do własnego udziału.
4. `POST /sign-requests` wysyła identyfikator grupy, nazwę, hash i cały dokument.
5. Serwer zapisuje prośbę ze statusem `pending`.
6. Serwer wysyła członkom grupy `sign_request_new`.

Inicjator jest członkiem grupy, więc jego własny udział liczy się do progu. Dla progu `k`
potrzebuje zwykle jeszcze `k - 1` zatwierdzeń innych osób.

### 7.9. Obejrzenie prośby

1. Członek pobiera szczegóły przez `GET /sign-requests/{id}`.
2. Widzi inicjatora, grupę, nazwę, datę, hash i zawartość dokumentu.
3. Klient sam liczy SHA-256 pobranego pliku.
4. Jeśli hash się nie zgadza, blokuje zatwierdzenie i pokazuje błąd integralności.
5. Użytkownik świadomie wybiera „Zatwierdź” albo „Odrzuć”.

Nie wolno zatwierdzać dokumentu wyłącznie na podstawie nazwy pliku i hasha.

### 7.10. Zatwierdzenie

1. Zatwierdzający podaje to samo hasło lokalne, które ustawił przy pierwszym logowaniu.
2. Klient odszyfrowuje jego udział.
3. Pobiera publiczny klucz tożsamości inicjatora.
4. Szyfruje udział w nowej kopercie dla inicjatora.
5. `POST /sign-requests/{id}/approve` wysyła kopertę.
6. Serwer zapisuje jedną decyzję użytkownika i powiadamia inicjatora.
7. Jawny udział nie trafia do logów ani bazy serwera.

Ponowne zatwierdzenie tej samej prośby przez tę samą osobę jest odrzucane.

### 7.11. Odrzucenie

1. Użytkownik wybiera „Odrzuć” i opcjonalnie podaje krótki powód.
2. `POST /sign-requests/{id}/reject` zapisuje decyzję bez koperty.
3. Serwer powiadamia inicjatora.
4. Jedno odrzucenie nie kończy automatycznie prośby, jeśli nadal można zebrać próg.
5. Gdy liczba możliwych udziałów spadnie poniżej `k`, status zmienia się na `failed`.

### 7.12. Zebranie udziałów i podpis

1. Inicjator pobiera przez `GET /sign-requests/{id}` tylko koperty przeznaczone dla siebie.
2. Otwiera je własnym prywatnym kluczem tożsamości.
3. Sprawdza zgodność `key_id`, progu, pola, krzywej i identyfikatora grupy.
4. Po zebraniu `k` udziałów uruchamia `reconstruct_secret()`.
5. Tworzy obiekt klucza przez `int_to_private_key()`.
6. `validate_private_key()` porównuje go z publicznym kluczem grupy.
7. Aplikacja podpisuje dokładne bajty dokumentu funkcją ECDSA/SHA-256.
8. Sprawdza podpis lokalnie przed wysłaniem.
9. `POST /sign-requests/{id}/complete` wysyła podpis DER.
10. Serwer ustawia status `completed` i usuwa niepotrzebne koperty.
11. Klient usuwa referencje do jawnych udziałów i odtworzonego klucza.

Python nie gwarantuje fizycznego wyzerowania pamięci, więc „usunięcie z RAM-u” oznacza tu
najlepszą dostępną próbę ograniczenia czasu życia sekretu.

### 7.13. Zapis gotowego podpisu

1. Użytkownik pobiera podpis przez `GET /sign-requests/{id}/signature`.
2. Zapisuje go jako osobny plik, np. `umowa.pdf.sig`.
3. Oryginalny dokument nie jest modyfikowany.
4. Klucz publiczny grupy można wyeksportować jako `.pem`.

### 7.14. Weryfikacja podpisu

Weryfikacja nie wymaga konta, udziałów ani klucza prywatnego:

```text
dokument + podpis .sig + zaufany klucz publiczny grupy
        ↓
ECDSA/SHA-256 verify
        ↓
podpis poprawny albo niepoprawny
```

Zmiana choćby jednego bajtu dokumentu, podpis z innego klucza albo uszkodzony DER daje wynik
„niepoprawny”.

### 7.15. Użytkownik był offline

1. Serwer zapisuje dokumenty i koperty przed wysłaniem powiadomienia.
2. Nieobecny użytkownik nie dostaje zdarzenia WebSocket.
3. Po zalogowaniu klient wykonuje zwykłe żądania `GET`.
4. Widzi czekający udział lub prośbę i obsługuje ją normalnie.

WebSocket jest wygodnym dzwonkiem, a nie kanałem dostawy danych.

### 7.16. Utrata połączenia

-   przerwane `GET` można bezpiecznie ponowić;
-   operacje `POST` powinny używać identyfikatora żądania lub ograniczeń unikalności, aby ponowienie
    nie utworzyło drugiej decyzji, grupy albo prośby;
-   brak zdarzenia WebSocket nie zmienia stanu w bazie;
-   klient po ponownym połączeniu pobiera aktualny stan.

### 7.17. Anulowanie prośby

1. Tylko inicjator może anulować aktywną prośbę.
2. Serwer ustawia status `cancelled`.
3. Kolejne odpowiedzi i próba ukończenia są odrzucane.
4. Serwer usuwa oczekujące koperty z udziałami.
5. Członkowie dostają `sign_request_cancelled`.

### 7.18. Utrata komputera lub hasła lokalnego

Bez prywatnego klucza tożsamości albo hasła lokalnego członek nie otworzy starych kopert
i udziałów. W wersji projektowej przyjmujemy model **jedno konto członka = jeden komputer**.
Odzyskiwanie urządzenia, backup klucza i ponowna dystrybucja udziałów nie są jeszcze
zaprojektowane. Utrata zbyt wielu udziałów może uniemożliwić dalsze podpisywanie.

## 8. Kontrakt REST i WebSocket

Poniższa lista opisuje planowany interfejs. Nazwy mogą zmienić się podczas implementacji,
ale odpowiedzialności endpointów powinny zostać takie same.

```text
# Sesja i konto
POST   /auth/login
GET    /me
PUT    /me/public-key

# Użytkownicy
GET    /users
GET    /users/{id}/public-key

# Grupy
POST   /groups
GET    /groups
GET    /groups/{id}
POST   /groups/{id}/distribution
GET    /groups/{id}/my-share
POST   /groups/{id}/shares/ack

# Prośby o podpis
POST   /sign-requests
GET    /sign-requests?role=incoming|mine
GET    /sign-requests/{id}
POST   /sign-requests/{id}/approve
POST   /sign-requests/{id}/reject
POST   /sign-requests/{id}/cancel
POST   /sign-requests/{id}/complete
GET    /sign-requests/{id}/signature

# Administracja
GET    /audit

# Powiadomienia
WS     /ws
```

Token lepiej przekazywać WebSocketowi w bezpiecznym mechanizmie uzgodnionym przez klienta
i serwer, a nie zapisywać go w adresie URL, ponieważ adresy często trafiają do logów.

Dokument jest danymi binarnymi. Najprostszy kontrakt to `multipart/form-data` przy tworzeniu
prośby. JSON nadaje się do metadanych i kopert zapisanych w Base64.

## 9. Szkic bazy danych

```text
users
  id, username, password_hash, role, identity_public_key

groups
  id, name, threshold, public_key_pem, key_id, status, created_by

group_members
  group_id, user_id, share_index, share_status, share_envelope

sign_requests
  id, group_id, initiator_id, doc_name, doc_sha256,
  doc_content, status, signature, created_at

sign_responses
  request_id, user_id, decision, reason, envelope, created_at

audit_events
  id, actor_id, action, object_type, object_id, created_at
```

Ważne ograniczenia:

-   `(group_id, user_id)` jest unikalne;
-   `(request_id, user_id)` jest unikalne;
-   admin ma `identity_public_key = NULL`;
-   baza nie przechowuje hasła lokalnego, prywatnych kluczy ani jawnych udziałów;
-   koperta udziału grupy jest usuwana po potwierdzeniu zapisu;
-   koperty odpowiedzi są usuwane po ukończeniu, anulowaniu lub wygaśnięciu prośby.

## 10. Ekrany aplikacji

### Przed zalogowaniem

-   **Połączenie i logowanie** — adres serwera, login, hasło;
-   **Pierwsza konfiguracja członka** — ustawienie hasła lokalnego i utworzenie tożsamości.

### Członek

-   **Moje grupy** — lista grup, próg, status udziału, odbiór udziału, eksport klucza publicznego;
-   **Nowy podpis** — wybór grupy i pliku, wysłanie prośby, postęp, anulowanie;
-   **Prośby do mnie** — dane inicjatora, podgląd dokumentu, hash, zatwierdzenie lub odrzucenie;
-   **Historia** — wysłane i obsłużone prośby;
-   **Weryfikacja** — dokument, `.sig`, publiczny klucz grupy i wynik.

### Administrator

-   **Użytkownicy** — role, stan klucza tożsamości, dostępność;
-   **Grupy** — tworzenie grupy, wybór członków i progu;
-   **Dystrybucja** — stan odbioru każdego udziału;
-   **Dziennik** — zdarzenia systemowe;
-   **Weryfikacja** — taka sama jak u członka.

Admin nie widzi ekranów podpisywania i zatwierdzania.

## 11. Statusy

### Grupa

```text
preparing → distributing → active
                         ↘ error
```

-   `preparing` — istnieją metadane, ale nie wysłano pełnej dystrybucji;
-   `distributing` — koperty czekają na potwierdzenia;
-   `active` — dystrybucja została zakończona;
-   `error` — dystrybucja nie została poprawnie zapisana.

### Prośba o podpis

```text
pending → completed
       ↘ failed
       ↘ cancelled
       ↘ expired
```

Serwer przyjmuje decyzje tylko dla `pending`. Status końcowy jest nieodwracalny.

## 12. Ustalone technologie

| Obszar                     | Wybór                             |
| -------------------------- | --------------------------------- |
| Język                      | Python 3.12+                      |
| GUI                        | PySide6 / Qt 6                    |
| Serwer                     | FastAPI + Uvicorn                 |
| Baza                       | SQLite                            |
| Komunikacja                | REST + WebSocket                  |
| Sesja                      | JWT HS256                         |
| Hasła logowania            | Argon2id                          |
| Biblioteka kryptograficzna | `cryptography`                    |
| Podpis                     | ECDSA P-256 + SHA-256, format DER |
| Podział klucza             | Shamir Secret Sharing             |
| Koperta                    | ECDH + HKDF-SHA256 + AES-256-GCM  |
| Testy                      | pytest                            |

PySide6 wybraliśmy ze względu na licencję LGPL, `QtWebSockets`, `QSettings` oraz wygodne
tworzenie tabel, list i okien dialogowych.

## 13. Co już działa w repozytorium

Gotowe i przetestowane są:

-   generowanie par ECDSA;
-   fingerprint klucza publicznego;
-   podział i rekonstrukcja SSS;
-   serializacja udziału do JSON;
-   podpis ECDSA/SHA-256 i weryfikacja;
-   import i eksport publicznych kluczy, podpisów i jawnych udziałów;
-   demonstracyjny przepływ CLI opisany w `README.md`.

Nie są jeszcze gotowe:

-   aplikacja PySide6;
-   serwer FastAPI i baza;
-   logowanie oraz JWT;
-   WebSocket;
-   klucze tożsamości;
-   funkcje `seal()` i `open_envelope()`;
-   szyfrowany zapis udziałów i klucza tożsamości;
-   pełna integracja scenariuszy z sekcji 7.

## 14. Bezpieczeństwo i znane ograniczenia

1. **Admin jest zaufanym dealerem.** Podczas tworzenia grupy zna cały klucz i wszystkie udziały.
2. **Inicjator odtwarza pełny klucz.** Przez krótką chwilę może nim podpisać dowolne dane.
   To nie jest threshold ECDSA/MPC; SSS tylko kontroluje dostęp do zwykłego klucza ECDSA.
3. **Python nie gwarantuje wymazania sekretów z RAM-u.**
4. **Serwer zna metadane.** Szyfrowanie kopert nie ukrywa uczestników ani czasu operacji.
5. **Serwer poświadcza nadawcę.** Koperta efemeryczna nie ma podpisu nadawcy.
6. **Podmiana klucza publicznego jest możliwa bez weryfikacji fingerprintów.**
7. **Wyciek prywatnego klucza odbiorcy pozwala otworzyć zachowane stare koperty.**
8. **JWT bez TLS nie chroni sesji.** W sieci lokalnej nadal należy użyć HTTPS/WSS albo jasno
   opisać, że wersja demonstracyjna nie chroni hasła logowania i tokenu przed podsłuchem.
9. **Dokumenty leżą na serwerze jawnie.** Projekt ukrywa udziały, ale nie treść podpisywanych
   dokumentów.
10. **Brak odzyskiwania urządzenia.** Utrata hasła lokalnego lub dysku oznacza utratę udziałów.
11. **Brak identyfikatora konkretnego podziału.** Obecny format udziału ma `key_id` klucza,
    ale nie rozróżnia dwóch niezależnych podziałów tego samego klucza. Przed integracją trzeba
    dodać `share_set_id` do kontraktu.
12. **Brak limitu dokumentu.** Serwer i klient muszą ustalić maksymalny rozmiar pliku.

## 15. Decyzje do zamknięcia przed integracją

-   X25519 czy P-256 dla kluczy tożsamości i kopert;
-   Argon2id czy scrypt dla lokalnego KDF;
-   dokładny binarny format kluczy ECDH i format AAD;
-   dodanie `share_set_id` do udziałów;
-   certyfikat TLS i sposób zaufania do niego w sieci lokalnej;
-   czas ważności JWT i sposób ponownego logowania;
-   limit wielkości dokumentu oraz czas wygaśnięcia prośby;
-   czy publiczne klucze tożsamości można wymieniać, a jeśli tak — jaka jest procedura;
-   polityka backupu i ponownej dystrybucji po utracie urządzenia.

Do czasu podjęcia tych decyzji nie należy utrwalać odpowiadających im formatów w bazie
ani w plikach, bo późniejsza migracja będzie niepotrzebnie trudna.
