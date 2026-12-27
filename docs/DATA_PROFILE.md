# Data Profile

Generated with DuckDB from the four synthetic CSV files.
No sample rows, patient IDs, names, addresses, or birth dates are included.
Row numbers are 1-based data rows (excluding the header).

## patients.csv

- Column headers (exactly as written): `Id, BIRTHDATE, DEATHDATE, SSN, DRIVERS, PASSPORT, PREFIX, FIRST, LAST, SUFFIX, MAIDEN, MARITAL, RACE, ETHNICITY, GENDER, BIRTHPLACE, ADDRESS, CITY, STATE, COUNTY, ZIP, LAT, LON, HEALTHCARE_EXPENSES, HEALTHCARE_COVERAGE`
- Row count: 3539

| Column | Blank values | Date format pattern |
|---|---:|---|
| `Id` | 0 | n/a (not a date column) |
| `BIRTHDATE` | 0 | YYYY-MM-DD |
| `DEATHDATE` | 2000 | YYYY-MM-DD |
| `SSN` | 0 | n/a (not a date column) |
| `DRIVERS` | 55 | n/a (not a date column) |
| `PASSPORT` | 104 | n/a (not a date column) |
| `PREFIX` | 60 | n/a (not a date column) |
| `FIRST` | 0 | n/a (not a date column) |
| `LAST` | 0 | n/a (not a date column) |
| `SUFFIX` | 3477 | n/a (not a date column) |
| `MAIDEN` | 2424 | n/a (not a date column) |
| `MARITAL` | 292 | n/a (not a date column) |
| `RACE` | 0 | n/a (not a date column) |
| `ETHNICITY` | 0 | n/a (not a date column) |
| `GENDER` | 0 | n/a (not a date column) |
| `BIRTHPLACE` | 0 | n/a (not a date column) |
| `ADDRESS` | 0 | n/a (not a date column) |
| `CITY` | 0 | n/a (not a date column) |
| `STATE` | 0 | n/a (not a date column) |
| `COUNTY` | 0 | n/a (not a date column) |
| `ZIP` | 1660 | n/a (not a date column) |
| `LAT` | 0 | n/a (not a date column) |
| `LON` | 0 | n/a (not a date column) |
| `HEALTHCARE_EXPENSES` | 0 | n/a (not a date column) |
| `HEALTHCARE_COVERAGE` | 0 | n/a (not a date column) |

- Fully duplicated rows: 0

## conditions.csv

- Column headers (exactly as written): `START, STOP, PATIENT, ENCOUNTER, CODE, DESCRIPTION`
- Row count: 35874

| Column | Blank values | Date format pattern |
|---|---:|---|
| `START` | 0 | YYYY-MM-DD |
| `STOP` | 22007 | YYYY-MM-DD |
| `PATIENT` | 0 | n/a (not a date column) |
| `ENCOUNTER` | 0 | n/a (not a date column) |
| `CODE` | 0 | n/a (not a date column) |
| `DESCRIPTION` | 0 | n/a (not a date column) |

- `CODE`: 152 distinct values: `10509002`, `109838007`, `110030002`, `11218009`, `124171000119105`, `126906006`, `127013003`, `127295002`, `128613002`, `1501000119109`, `1551000119108`, `156073000`, `157141000119108`, `15724005`, `15777000`, `16114001`, `161622006`, `162573006`, `162864005`, `1734006`, `185086009`, `190905008`, `19169002`, `192127007`, `195662009`, `195967001`, `196416002`, `197927001`, `198992004`, `200936003`, `201834006`, `22298006`, `22325002`, `225444004`, `230265002`, `230690007`, `232353008`, `233604007`, `233678006`, `235919008`, `236077008`, `237602007`, `239720000`, `239872002`, `239873007`, `24079001`, `241929008`, `249944006`, `254632001`, `254637007`, `254837009`, `262574004`, `263102004`, `26929004`, `271737000`, `275272006`, `27942005`, `283371005`, `283385000`, `284549007`, `284551006`, `301011002`, `302870006`, `307731004`, `30832001`, `309557009`, `314994000`, `33737001`, `359817006`, `35999006`, `363406005`, `367498001`, `368581000119106`, `36971009`, `370143000`, `370247008`, `386806002`, `38822007`, `398254007`, `39848009`, `399211009`, `40055000`, `40275004`, `403190006`, `403191005`, `403192003`, `408512008`, `410429000`, `422034002`, `424132000`, `427089005`, `428251008`, `429007001`, `429280009`, `431855005`, `431856006`, `433144002`, `43878008`, `44054006`, `443165006`, `444448004`, `444470001`, `44465007`, `444814009`, `446096008`, `449868002`, `47505003`, `47693006`, `49436004`, `53741008`, `55680006`, `55822004`, `5602001`, `58150001`, `59621000`, `6072007`, `60951000119105`, `62106007`, `62564004`, `64859006`, `65275009`, `65363002`, `65710008`, `65966004`, `67811000119102`, `68496003`, `698754002`, `69896004`, `703151001`, `70704007`, `707577004`, `713197008`, `7200002`, `723857007`, `72892002`, `74400008`, `75498004`, `79586000`, `8011004`, `80394007`, `82423001`, `83664006`, `84757009`, `87433001`, `88805009`, `90560007`, `90781000119102`, `92691004`, `93761005`, `94260004`, `95417003`, `97331000119101`
- Fully duplicated rows: 0
- Patient IDs not matching `Id` in `patients.csv` (count only): 0

## medications.csv

- Column headers (exactly as written): `START, STOP, PATIENT, PAYER, ENCOUNTER, CODE, DESCRIPTION, BASE_COST, PAYER_COVERAGE, DISPENSES, TOTALCOST, REASONCODE, REASONDESCRIPTION`
- Row count: 371210

| Column | Blank values | Date format pattern |
|---|---:|---|
| `START` | 0 | YYYY-MM-DDTHH:MM:SSZ |
| `STOP` | 11819 | YYYY-MM-DDTHH:MM:SSZ |
| `PATIENT` | 0 | n/a (not a date column) |
| `PAYER` | 0 | n/a (not a date column) |
| `ENCOUNTER` | 0 | n/a (not a date column) |
| `CODE` | 0 | n/a (not a date column) |
| `DESCRIPTION` | 0 | n/a (not a date column) |
| `BASE_COST` | 0 | n/a (not a date column) |
| `PAYER_COVERAGE` | 0 | n/a (not a date column) |
| `DISPENSES` | 0 | n/a (not a date column) |
| `TOTALCOST` | 0 | n/a (not a date column) |
| `REASONCODE` | 83270 | n/a (not a date column) |
| `REASONDESCRIPTION` | 83270 | n/a (not a date column) |

- `CODE`: 161 distinct values: `1000126`, `1014676`, `1014678`, `1043400`, `1049221`, `1049630`, `1049635`, `105078`, `105585`, `106258`, `106892`, `1091392`, `1094107`, `1100184`, `1114085`, `1190795`, `1234995`, `1359133`, `1362805`, `1363309`, `1366343`, `1367439`, `1373463`, `141918`, `1534809`, `1599803`, `1601380`, `1605257`, `1650142`, `1652673`, `1656354`, `1659149`, `1659263`, `1660014`, `1665227`, `1719286`, `1723208`, `1729584`, `1732136`, `1732186`, `1734340`, `1734919`, `1735006`, `1736776`, `1736854`, `1740467`, `1790099`, `1803932`, `1804799`, `1808217`, `1809104`, `1856546`, `1860154`, `1860480`, `1870230`, `1873983`, `1940648`, `1946840`, `197319`, `197361`, `197378`, `197541`, `197591`, `197604`, `198014`, `198031`, `198240`, `198405`, `198767`, `200033`, `200064`, `2001499`, `204892`, `205532`, `205923`, `2119714`, `2123111`, `235389`, `241834`, `243670`, `259255`, `308136`, `308182`, `308192`, `308971`, `309043`, `309045`, `309097`, `309362`, `309845`, `310261`, `310325`, `310385`, `310436`, `310798`, `310965`, `311372`, `311700`, `311989`, `311995`, `312615`, `312617`, `312938`, `312961`, `313002`, `313185`, `313782`, `313820`, `313988`, `314076`, `314077`, `314231`, `389221`, `477045`, `483438`, `542347`, `562251`, `562366`, `583214`, `596926`, `608139`, `665078`, `705129`, `727762`, `748856`, `748879`, `748962`, `749762`, `749785`, `749882`, `751905`, `752899`, `757594`, `789980`, `807283`, `831533`, `833036`, `833135`, `834061`, `834102`, `834357`, `849574`, `855332`, `856980`, `856987`, `857005`, `860975`, `861467`, `865098`, `895994`, `896209`, `897122`, `897718`, `904419`, `966222`, `978950`, `979492`, `996740`, `997223`, `997488`, `997501`
- `REASONCODE`: 40 distinct values: `10509002`, `109838007`, `11218009`, `185086009`, `190905008`, `192127007`, `195662009`, `195967001`, `200936003`, `201834006`, `230265002`, `233678006`, `239872002`, `239873007`, `24079001`, `254837009`, `26929004`, `271737000`, `301011002`, `363406005`, `36923009`, `36971009`, `38822007`, `40275004`, `424132000`, `43878008`, `44054006`, `444814009`, `47505003`, `55822004`, `59621000`, `67811000119102`, `69896004`, `723857007`, `75498004`, `87433001`, `88805009`, `90560007`, `94260004`, `95417003`
- Fully duplicated rows: 0
- Patient IDs not matching `Id` in `patients.csv` (count only): 0

## observations.csv

- Column headers (exactly as written): `DATE, PATIENT, ENCOUNTER, CODE, DESCRIPTION, VALUE, UNITS, TYPE`
- Row count: 1480409

| Column | Blank values | Date format pattern |
|---|---:|---|
| `DATE` | 0 | YYYY-MM-DDTHH:MM:SSZ |
| `PATIENT` | 0 | n/a (not a date column) |
| `ENCOUNTER` | 69531 | n/a (not a date column) |
| `CODE` | 0 | n/a (not a date column) |
| `DESCRIPTION` | 0 | n/a (not a date column) |
| `VALUE` | 0 | n/a (not a date column) |
| `UNITS` | 51831 | n/a (not a date column) |
| `TYPE` | 0 | n/a (not a date column) |

- `CODE`: 155 distinct values: `10230-1`, `10480-2`, `10834-0`, `14959-1`, `1742-6`, `1751-7`, `17861-6`, `18262-6`, `19123-9`, `1920-8`, `1975-2`, `19926-5`, `2028-9`, `20454-5`, `20505-4`, `20565-8`, `20570-8`, `2069-3`, `2075-0`, `2085-9`, `2093-3`, `21000-5`, `2160-0`, `21905-5`, `21906-3`, `21907-1`, `21908-9`, `21924-6`, `2276-4`, `2339-0`, `2345-7`, `2498-4`, `2500-7`, `2502-3`, `2514-8`, `25428-4`, `2571-8`, `26453-1`, `26464-8`, `26515-7`, `2708-6`, `2823-3`, `28245-9`, `2857-1`, `2885-2`, `29303009`, `29463-7`, `2947-0`, `2951-2`, `3016-3`, `3024-7`, `30385-9`, `30428-7`, `3094-0`, `32167-9`, `32207-3`, `32465-7`, `32623-1`, `33037-3`, `33728-7`, `33756-8`, `33762-6`, `33914-3`, `38265-5`, `38483-4`, `39156-5`, `417181009`, `42719-5`, `44667-4`, `4544-3`, `4548-4`, `46240-8`, `46288-7`, `49765-1`, `55277-8`, `5767-9`, `5770-3`, `5778-6`, `57905-2`, `5792-7`, `5794-3`, `5797-6`, `5799-2`, `5802-4`, `5803-2`, `5804-0`, `5811-5`, `59557-9`, `59576-9`, `6075-6`, `6082-2`, `6085-5`, `6095-4`, `6106-9`, `6158-0`, `6189-5`, `6206-7`, `6246-3`, `6248-9`, `6273-7`, `6276-0`, `6298-4`, `6299-2`, `63513-6`, `66519-0`, `66524-0`, `66529-9`, `66534-9`, `6690-2`, `6768-6`, `6833-8`, `6844-5`, `69453-9`, `718-7`, `71802-3`, `71970-8`, `71972-4`, `72106-8`, `72166-2`, `72514-3`, `7258-7`, `74006-8`, `75325-1`, `75443-2`, `76690-7`, `77606-2`, `777-3`, `785-6`, `786-4`, `787-2`, `788-0`, `789-8`, `80271-0`, `8302-2`, `8310-5`, `84215-3`, `8462-4`, `8480-6`, `85318-4`, `85319-2`, `85337-4`, `85339-0`, `85343-2`, `85344-0`, `85352-3`, `88020-3`, `88021-1`, `88040-1`, `8867-4`, `89579-7`, `9279-1`, `9843-4`, `DALY`, `QALY`, `QOLS`
- `UNITS`: 39 distinct values: `%`, `/min`, `10*3/uL`, `10*6/uL`, `Cel`, `K/uL`, `U/L`, `[iU]/L`, `a`, `cm`, `fL`, `g/L`, `g/dL`, `kU/L`, `kg`, `kg/m2`, `mL/min`, `mL/min/{1.73_m2}`, `m[IU]/L`, `mg/dL`, `mg/g`, `mm`, `mm[Hg]`, `mmol/L`, `ng/dl`, `ng/mL`, `null`, `pH`, `pg`, `pg/mL`, `ratio`, `ug/L`, `ug/dL`, `units`, `{#}`, `{T-score}`, `{count}`, `{nominal}`, `{score}`
- `TYPE`: 2 distinct values: `numeric`, `text`
- Fully duplicated rows: 1249
- Patient IDs not matching `Id` in `patients.csv` (count only): 0

## Additional profile notes

- `patients.csv` has 0 duplicate `Id` values.
- `observations.UNITS` has 1539 rows with the literal string `null` (all in `TYPE='text'` rows); 108308 rows have non-numeric `VALUE` (all in `TYPE='text'` rows).
- HbA1c (`4548-4`) has 31234 rows, all with unit `%`, all numeric and non-negative.
- Medication rows containing `metformin` in `DESCRIPTION`: RxNorm `860975` (`24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet`), 28065 rows.
- Condition `44054006` (Diabetes): 382 rows.
- Stop date earlier than start date (calendar dates as written): 70 rows in `medications.csv`, 0 in `conditions.csv`.
- Impossible dates: 0 across all date columns.
