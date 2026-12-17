# Fronius inverter extended for Domoticz

[English](#english) | [Magyar](#magyar)

![Version](https://img.shields.io/badge/version-0.1.0-blue)
![Release date](https://img.shields.io/badge/release-2026--12--15-blue)
![Devices](https://img.shields.io/badge/devices-42-blue)
![Local API](https://img.shields.io/badge/API-Fronius%20Solar%20API-green)
![P1 Smart Meter](https://img.shields.io/badge/P1%20Smart%20Meter-supported-green)
![Multi-inverter](https://img.shields.io/badge/multi--inverter-supported-green)
![Cloud](https://img.shields.io/badge/cloud-not%20required-green)

---

## English

### Overview

Fronius inverter extended is a Python plugin for Domoticz that monitors Fronius solar inverters through the local Fronius Solar API without requiring cloud services or a Solar.web account for monitoring.

The plugin automatically identifies the inverter and retrieves production, electrical measurements, operating status and Datamanager information. Daily, monthly and annual production statistics are calculated from Domoticz history.

A compatible existing Domoticz P1 Smart Meter can be used instead of the native Fronius meter for instantaneous grid measurements. Additional inverters of any manufacturer can be included in the system-wide self-consumption and self-sufficiency calculations.

Developed by the **Szélessáv Foundation** as part of the Szélessáv Smart Home project.

### Important – Energy monitoring capabilities

| Function | Inverter only | Fronius meter via PowerFlow | Domoticz P1 meter |
|---|:---:|:---:|:---:|
| Instantaneous and cumulative solar production | Yes | Yes | Yes |
| Daily, monthly and annual production | Yes | Yes | Yes |
| Electrical measurements and inverter status | Yes | Yes | Yes |
| MPPT monitoring and calculated efficiency | Conditional | Conditional | Conditional |
| Instantaneous grid import and export | No | Yes | Yes |
| Self-consumption and self-sufficiency ratios | No | Conditional | Conditional |

A dedicated meter is not necessary for inverter monitoring. Grid measurements require either valid native `P_Grid` data or a compatible external bidirectional meter. Ratios require valid production data and confirmed absence of battery storage.

All 42 device definitions are created on a clean installation, even when some measurements are unavailable. Zero or previously recorded values must not automatically be interpreted as valid measurements. Available measurements depend on the inverter model, firmware and Solar API implementation.

### Compatibility and current limitations

Version 0.1.0 is an initial test release. A compatible local Solar API is required. Only one inverter per API endpoint is supported; separate endpoints may be configured as separate hardware instances. Other inverters can be included via Domoticz production devices. A verified model compatibility list is not yet available.

Native Fronius Smart Meter support is limited to instantaneous grid power from PowerFlow. Detailed meter measurements, cumulative and daily grid energy counters, reactive power, inverter temperature, operating hours and battery monitoring are not implemented. Household consumption and locally consumed solar power are calculated internally but are not exposed as separate devices in this version. Battery storage is detected where the API provides the relevant information; ratios and efficiency are set to zero when storage absence cannot be confirmed or battery power is nonzero.

### Alternative P1 Smart Meter and multiple inverter support

Compatible ADA P1 and HomeWizard P1 integrations can provide grid measurements if their combined electricity device exposes the required fields.

Related projects:

- [HomeWizard Wi-Fi P1 Meter Extended](https://github.com/szelessavalapitvany/HomeWizard-Wifi-p1-plugin-Extended)
- [ADA P1 Meter for Domoticz](https://github.com/szelessavalapitvany/ADA_P1_meter_for_Domoticz)

#### Device recognition and required measurements

External devices are queried through `type=command&param=getdevices&rid=IDX`. Recognition is based on JSON fields, not manufacturer or hardware type.

| JSON field | Bidirectional meter | Additional inverter |
|---|---|---|
| Usage | Required: import power | Required: AC production power |
| UsageDeliv | Required: export power | Must be absent |
| Counter | Required | Not required |
| CounterDeliv | Required | Must be absent |
| CounterToday | Not required | Required |
| LastUpdate | Required | Required |

Power values may be expressed in W or kW (including Watt, Watts, Kilowatt and Kilowatts); unitless values are treated as W. Disabled or timed-out devices are rejected. Measurements older than the greater of 300 seconds or three update intervals are rejected, as are timestamps more than 60 seconds in the future.

#### Configuration examples

Enter the device IDX values in **P1 or additional inverter IDX(s), comma-separated**.

| Configuration | Meter source and additional production |
|---|---|
| Empty | Native Fronius grid measurement, if available |
| `376` | External P1 meter |
| `376,433` | P1 meter and one additional inverter |
| `433,376` | Same configuration, different order |
| `376,433,520` | P1 meter and two additional inverters |
| `433` | Native Fronius grid measurement and one additional inverter |

The numbers are illustrative. Configure at most one bidirectional meter. Duplicate IDX values and the current instance's own production devices are ignored. Select only one AC production device per additional physical inverter; do not select aggregated production that already includes the monitored inverter.

The external meter takes precedence over native measurements. When only additional inverters are configured, native grid power is used if available. Invalid or unavailable configured external devices prevent the meter/ratio update; the plugin does not silently fall back to another source.

Additional inverter power is used only for the system-wide ratios (Units 62–63). It is not added to the monitored inverter's production counter or historical statistics. An existing legacy `FV_POWER` device may report site-level production rather than individual inverter production.

#### Important measurement considerations

All included production devices and loads must be within the same grid meter measurement boundary. Separately metered circuits, such as a dedicated heating tariff, are not automatically included. Different measurement timestamps can cause temporary discrepancies, particularly during rapid power changes. If export exceeds the calculated total production, the ratios are marked timed out.

### Main features

- Local HTTP or HTTPS Solar API communication and cloud-independent operation.
- Automatic inverter identification and serial number protection.
- Instantaneous and cumulative solar production.
- Daily, monthly and annual production from Domoticz history.
- AC voltage, current and network frequency.
- Apparent power and calculated power factor.
- Single-phase and three-phase measurements, depending on API support.
- Voltage, current and calculated power for up to four MPPT inputs, depending on available measurements.
- Calculated instantaneous inverter efficiency.
- Inverter model, serial number, rated power, status and error code.
- Datamanager product ID, hardware version, firmware version, identifier and API version.
- Native grid power and alternative Domoticz P1 Smart Meter support.
- Manufacturer-independent additional inverter integration.
- Instantaneous self-consumption and self-sufficiency ratios.
- 42 device definitions and seven default dashboard favorites on a clean installation.
- Automatic language selection with English fallback.
- Configurable update interval and logging level.
- Preservation of recognized legacy production devices and protection against decreasing energy counters.

### Finding your inverter on the local network

The inverter or Datamanager must be reachable from the Domoticz server. Check your router's DHCP client list for its IP address. If necessary, scan your own local network for HTTP/HTTPS services:

```bash
nmap -p 80,443 --open 192.168.1.0/24
```

Replace the example network with your own. Verify the Solar API using a browser or curl:

```bash
curl 'http://192.168.1.100/solar_api/v1/GetInverterInfo.cgi'
```

Replace the example IP with the actual address. A compatible endpoint should return JSON inverter information with a successful API status. Ensure that local Solar API access is enabled if your inverter requires it. For HTTPS use the configured port and a certificate trusted by Python; certificate validation is not disabled by the plugin.

### IMPORTANT – Assign a fixed IP address

> **Configure a permanent local IP address for the inverter, preferably using a static DHCP reservation.**

On OpenWrt: **Network → DHCP and DNS → Static Leases**. Do not expose the inverter API or Domoticz HTTP port to the internet.

### Requirements

- Domoticz with Python plugin support and access to its JSON API.
- A Fronius inverter with an accessible local Solar API.
- Local network connectivity and a fixed inverter IP address.
- Optional compatible native grid measurement or Domoticz P1 meter for energy ratios.
- Git for Git-based installation and updates.

The plugin uses standard Python libraries and does not require additional Python packages.

### Installation

Navigate to the Domoticz plugins directory:

```bash
cd /path/to/domoticz/plugins
```

For the Szélessáv OpenWrt Smart Home firmware:

```bash
cd /lib/domoticz/plugins
```

Clone this repository using the URL shown under the GitHub **Code** button:

```bash
git clone <repository-url> Domoticz-Fronius
```

Replace `<repository-url>` with the actual HTTPS clone URL before running the command. Alternatively, extract the repository into a single plugin subdirectory containing `plugin.py` and the supplied translation files. Restart Domoticz.

**Existing Fronius HTTP installations:** read the migration section below before installing a second copy.

### Configuration

Open **Setup → Hardware** in Domoticz and select **Fronius inverter extended**.

| Parameter | Description | Default |
|---|---|---|
| Domoticz IP Address | Domoticz server address | 127.0.0.1 |
| Port | Domoticz HTTP port | 8080 |
| Username | Domoticz username, if required | Empty |
| Password | Domoticz password, if required | Empty |
| Inverter IP Address | Fixed local inverter address | Required |
| Inverter port | Solar API port | 80 |
| P1 or additional inverter IDX(s), comma-separated | External meter and/or inverter device IDX values | Empty |
| Protocol | Inverter HTTP or HTTPS | HTTP |
| Update cycle minutes | Update interval, minimum 1 minute | 1 |
| Logging Level | Normal, Verbose or Debug options | Normal |

Domoticz API access is required for history, external devices and dashboard favorites. The Protocol option applies only to the inverter; the Domoticz API connection uses HTTP and optionally Basic authentication. Use trusted local network access.

#### Finding external device IDX values

Open **Setup → Devices** and copy the IDX of the combined P1 electricity device or each additional inverter's AC production device. Do not use the hardware ID, Unit number or separate tariff/phase sensors. In HomeWizard, select the combined device (typically Total power usage or Electricity).

```bash
curl -s 'http://127.0.0.1:8080/json.htm?type=command&param=getdevices&rid=376' | python3 -m json.tool
```

This example assumes trusted local API access. Check the required JSON fields above.

### Dashboard

The following devices are marked as favorites when first created:

| Unit | Device |
|---:|---|
| 6* | Solar production |
| 23 | Inverter status |
| 25 | Daily solar production |
| 26 | Monthly solar production |
| 27 | Yearly solar production |
| 62 | Self-consumption ratio |
| 63 | Self-sufficiency ratio |

*Preferred legacy Unit on a clean installation; existing installations may use a different Unit. Existing favorites are not overwritten. Grid import and export devices may be added manually. Without a meter, the ratios do not provide meaningful values.

### Available devices

| Unit | Device | Unit of measurement |
|---:|---|---|
| 1 | MPPT 1 current | A |
| 2 | AC current | A |
| 3 | Network frequency | Hz |
| 4 | AC voltage | V |
| 5 | MPPT 1 voltage | V |
| 6 | Solar production | W / kWh |
| 20 | Inverter model | Text |
| 21 | Inverter serial number | Text |
| 22 | Inverter rated power | W |
| 23 | Inverter status | Alert |
| 24 | Inverter error code | Text |
| 25 | Daily solar production | kWh |
| 26 | Monthly solar production | kWh |
| 27 | Yearly solar production | kWh |
| 28 | Apparent power | VA |
| 30 | Power factor | cos φ |
| 31 | Voltage L1 | V |
| 32 | Voltage L2 | V |
| 33 | Voltage L3 | V |
| 34 | Current L1 | A |
| 35 | Current L2 | A |
| 36 | Current L3 | A |
| 37 | MPPT 1 power | W |
| 38 | MPPT 2 voltage | V |
| 39 | MPPT 2 current | A |
| 40 | MPPT 2 power | W |
| 41 | MPPT 3 voltage | V |
| 42 | MPPT 3 current | A |
| 43 | MPPT 3 power | W |
| 44 | MPPT 4 voltage | V |
| 45 | MPPT 4 current | A |
| 46 | MPPT 4 power | W |
| 50 | Datamanager type | Text |
| 51 | Datamanager hardware version | Text |
| 52 | Datamanager firmware version | Text |
| 53 | Datamanager ID | Text |
| 54 | API version | Text |
| 55 | Inverter efficiency | % |
| 60 | Grid import power | W |
| 61 | Grid export power | W |
| 62 | Self-consumption ratio | % |
| 63 | Self-sufficiency ratio | % |

Units 1–6 are preferred legacy positions; existing DeviceIDs are matched before allocating free Units 1–19. Units 20–63 are extended devices with gaps reserved for future functionality. Units 60–63 depend on grid measurements. Some devices remain at zero or `-` when optional API fields are missing.

### Production statistics and data preservation

Units 25–27 represent today's, current calendar month's and current calendar year's production. Today's value is obtained from the production device's `CounterToday`. Monthly and yearly values sum earlier daily records from the Domoticz counter graph (`range=year`, field `v`) and today's value. Missing historical days are not reconstructed or estimated; incomplete history yields incomplete totals. Lifetime energy is not annual production.

The plugin prefers the `F_PAC` production device and falls back to `FV_POWER`. Live production uses `PAC` and `TOTAL_ENERGY`, with PowerFlow `P` and `E_Total` as fallback. The legacy `FV_POWER` device prefers site-level values when available. Missing or negative cumulative energy values retain the previous counter where possible; decreasing counters are rejected. A detected serial number change stops updates to protect existing history.

New numeric devices are initialized to zero and text devices to `-`. Existing nonempty values are not reset at startup. Missing optional fields are refreshed with zero or `-` and `TimedOut=0`; this is not proof of a measured zero. Actual communication failures may mark affected devices timed out while preserving values. Missing history or daily counter data can also cause timeouts on production statistics.

### Understanding the energy indicators

These calculations apply to battery-free systems and use instantaneous AC production, not accumulated energy:

```text
Total solar production = Own inverter AC production + Additional inverter AC production
Consumption = Total solar production + Grid import − Grid export
Self-consumption = Total solar production − Grid export
Self-consumption ratio = Self-consumption / Total solar production × 100
Self-sufficiency ratio = Self-consumption / Consumption × 100
```

The first ratio answers how much of the generated solar power is used locally. The second answers how much of the current consumption is covered by solar production. Consumption and self-consumed power are intermediate calculations, not separate devices. A zero denominator results in a zero ratio.

| Measurement | Solar surplus | Insufficient production |
|---|---:|---:|
| Own inverter production | 3000 W | 600 W |
| Additional inverter production | 2000 W | 400 W |
| Total production | 5000 W | 1000 W |
| Consumption | 2000 W | 4000 W |
| Grid import | 0 W | 3000 W |
| Grid export | 3000 W | 0 W |
| Self-consumed power | 2000 W | 1000 W |
| Self-consumption ratio | 40% | 100% |
| Self-sufficiency ratio | 100% | 25% |

These are instantaneous indicators, not daily, monthly or annual energy ratios.

#### Inverter efficiency

```text
MPPT power = Voltage × Current
DC input power = Sum of available MPPT powers (1–4)
Inverter efficiency = AC output power / DC input power × 100
```

The calculation requires valid MPPT measurements, positive DC input power, AC output within the calculated DC power, and confirmed absence of battery storage. It returns zero if these conditions are not met. Missing entire MPPT channels can affect accuracy. This is an indicative calculation, not a certified efficiency measurement. Total DC power is not published as a separate device.

### Inverter status and error monitoring

Unit 23 is a Domoticz Alert device showing the reported inverter state. Status code 7 indicates running; code 13 or the reported Sleeping state can be displayed as Night standby. A communication failure displays Communication error. Unit 24 displays the reported error code separately; consult the inverter documentation for its meaning. Nonzero error codes do not automatically trigger a critical alert in this version.

Night standby is based on API status, not calculated sunrise or sunset. If the inverter becomes unreachable at night, the plugin does not assume zero production. External P1 grid updates can continue when valid external measurements are available, but ratios require valid inverter production. Check timestamps and timeout status before using measurements in automation.

### Integration with smart home automation

Standard Domoticz devices can be used for solar surplus-based heat pump operation, domestic hot water production, EV charging and scheduling flexible electrical loads. The plugin provides monitoring data only; equipment control requires suitable automation rules or separate control plugins. Use validated, fresh measurements and appropriate safeguards.

### Supported languages

Translation files follow the pattern `fronius_translate_<language>.json`. The plugin automatically selects the Domoticz language, falls back to English if the translation file is missing or unreadable, and uses the original key when a translation is absent. Existing device names are not automatically renamed. The available languages depend on the files included in the repository.

### Updating and migrating from the original Fronius HTTP plugin

For an existing Git installation, navigate to the actual plugin directory and run:

```bash
git pull
```

Restart Domoticz. For the default installation described above, the directory is `/lib/domoticz/plugins/Domoticz-Fronius` on the Szélessáv firmware.

The plugin retains the original hardware key `FroniusHttp` and recognizes legacy DeviceIDs `F_IDC`, `F_IAC`, `F_FAC`, `F_UAC`, `F_UDC`, `F_PAC` and `FV_POWER`. To retain IDX values and measurement history, do not delete the existing hardware or its devices.

1. Back up the Domoticz database and existing plugin directory.
2. Stop Domoticz and replace the old plugin files in the existing directory with the new files, including translations. Do not install two plugins with the same hardware key.
3. Restart Domoticz and verify the existing hardware settings, especially Mode1–Mode6 (inverter address, port, external IDX list, protocol, interval and logging).
4. Confirm the original production device IDX, cumulative counter and historical graphs remain unchanged before relying on new statistics.

Extended devices are created in unused designated Units starting at 20. Existing incompatible DeviceIDs at these positions are not overwritten during normal updates. The migration is intended for compatible legacy installations; verify the result before removing any backup. A replacement physical inverter with a different serial or lower counter requires a separate migration strategy.

### Troubleshooting

**Inverter not detected:** verify IP address, port, protocol, Solar API enablement and the GetInverterInfo response. The endpoint must report exactly one inverter. Repeat during production hours if necessary.

**Production available but ratios missing or zero:** check the P1 IDX list, required JSON fields, LastUpdate timestamps, native P_Grid data and battery detection. Confirm that all inverters within the meter boundary are included exactly once.

**Monthly or yearly production too low:** check the original production device's CounterToday and daily counter graph. Incomplete Domoticz history cannot be reconstructed by this plugin.

**Updates stopped or counters not increasing:** inspect logs for changed serial number, decreasing energy counter, invalid DeviceID or API failures. Do not reset counters merely to suppress warnings.

Enable Verbose or Debug logging if needed. API requests have a five-second timeout per request; old values may remain visible after failures.

### Reporting issues

Please include inverter model, firmware/Datamanager version, meter type and selected source, plugin and Domoticz versions, and relevant logs. Remove credentials, serial numbers and other sensitive information before publishing. Submit reports through the Issues tab of this repository.

### Project information

The plugin is developed as part of the **Szélessáv Smart Home** project, focusing on manufacturer-independent, local and cloud-independent home automation with OpenWrt and Domoticz.

- Website: https://www.szelessavmuhely.hu/en/
- Plugin website: https://www.szelessavmuhely.hu/en/fronius_inverter
- GitHub: https://github.com/szelessavalapitvany

### License

See the repository's LICENSE file for the applicable license terms. This is an independent community-developed plugin, not an official Fronius product or integration.

---

## Magyar

### Áttekintés

A Fronius inverter extended egy Domoticz Python plugin, amely a Fronius napelemes inverterek helyi Solar API-ján keresztül biztosítja a termelési és energetikai adatok monitorozását. A monitorozáshoz nincs szükség felhőszolgáltatásra vagy Solar.web felhasználói fiókra.

A plugin automatikusan azonosítja az invertert, lekérdezi a termelési adatokat, a villamos mérési és üzemi paramétereket, valamint a Datamanager információit. A napi, havi és éves termelési statisztika a Domoticz történeti adataiból készül.

A Fronius saját mérője helyett a Domoticz rendszerben már rendelkezésre álló kompatibilis P1 okosmérő is használható a pillanatnyi hálózati mérésekhez. A saját felhasználás és az önellátottság rendszerszintű számításába tetszőleges gyártójú további inverterek is bevonhatók.

A fejlesztést a **Szélessáv Közhasznú Alapítvány** végzi a Szélessáv Okos Otthon projekt keretében.

### Fontos – Az energetikai monitorozás lehetőségei

| Funkció | Csak inverter | Fronius mérő PowerFlow adatokkal | Domoticz P1 mérő |
|---|:---:|:---:|:---:|
| Pillanatnyi és kumulált napelemes termelés | Igen | Igen | Igen |
| Napi, havi és éves termelés | Igen | Igen | Igen |
| Villamos mérési adatok és inverterállapot | Igen | Igen | Igen |
| MPPT monitorozás és számított hatásfok | Feltételes | Feltételes | Feltételes |
| Pillanatnyi hálózati vételezés és visszatáplálás | Nem | Igen | Igen |
| Saját felhasználás és önellátottság aránya | Nem | Feltételes | Feltételes |

Az inverter monitorozásához nem szükséges külön fogyasztásmérő. A hálózati adatokhoz érvényes saját `P_Grid` adat vagy kompatibilis külső kétirányú mérő szükséges. Az arányszámokhoz érvényes termelési adatok és az akkumulátoros tárolás hiányának igazolása szükséges.

Új telepítéskor mind a 42 eszköz létrejön, akkor is, ha egyes mérési adatok nem érhetők el. A nulla vagy korábban rögzített érték nem feltétlenül jelent érvényes aktuális mérést. Az elérhető adatok az inverter típusától, firmware-verziójától és Solar API-jától függenek.

### Kompatibilitás és a jelenlegi verzió korlátozásai

A 0.1.0 az első tesztverzió. Kompatibilis helyi Solar API szükséges. Egy API-végponton keresztül egyetlen inverter kezelhető; külön végponttal rendelkező inverterek külön hardverpéldányként vehetők fel. További inverterek a Domoticz termelési eszközein keresztül vonhatók be. Ellenőrzött típuskompatibilitási lista még nem áll rendelkezésre.

A Fronius Smart Meter támogatása jelenleg a PowerFlow pillanatnyi hálózati teljesítményadatára korlátozódik. A részletes mérőadatok, kumulált és napi hálózati energiaértékek, meddő teljesítmény, inverterhőmérséklet, üzemórák és akkumulátormonitorozás még nem implementált funkciók. A háztartás fogyasztását és a helyben felhasznált napelemes teljesítményt a plugin belsőleg kiszámítja, de ezek még nem jelennek meg önálló eszközként. Az akkumulátor felismerése az API-adatok alapján történik; ha a tároló hiánya nem igazolható, vagy az akkumulátor teljesítménye nem nulla, az arányszámok és a hatásfok nulla értéket kapnak.

### Alternatív P1 okosmérő és több inverter támogatása

A kompatibilis ADA P1 és HomeWizard P1 integrációk hálózati adatforrásként használhatók, ha az összetett villamosenergia-mérő eszközük biztosítja a szükséges mezőket.

Kapcsolódó fejlesztések:

- [HomeWizard Wi-Fi P1 Meter Extended](https://github.com/szelessavalapitvany/HomeWizard-Wifi-p1-plugin-Extended)
- [ADA P1 Meter for Domoticz](https://github.com/szelessavalapitvany/ADA_P1_meter_for_Domoticz)

#### Az eszközök felismerése és a szükséges mérési adatok

A külső eszközök lekérdezése a `type=command&param=getdevices&rid=IDX` API-hívással történik. A felismerés a JSON-mezők, nem a gyártó vagy hardvertípus alapján történik.

| JSON-mező | Kétirányú energiamérő | További inverter |
|---|---|---|
| Usage | Kötelező: vételezett teljesítmény | Kötelező: AC termelési teljesítmény |
| UsageDeliv | Kötelező: visszatáplált teljesítmény | Nem lehet jelen |
| Counter | Kötelező | Nem szükséges |
| CounterDeliv | Kötelező | Nem lehet jelen |
| CounterToday | Nem szükséges | Kötelező |
| LastUpdate | Kötelező | Kötelező |

A teljesítmény W vagy kW egységben adható meg (Watt, Watts, Kilowatt és Kilowatts is elfogadott); egység nélkül W az alapértelmezés. A letiltott vagy időtúllépéses külső eszközök adatait a plugin elutasítja. A 300 másodpercnél vagy a frissítési időköz háromszorosánál régebbi adatok közül a nagyobb határérték érvényes; a több mint 60 másodperccel jövőbeli időbélyeg is érvénytelen.

#### Konfigurációs példák

Az IDX-azonosítókat a **P1 or additional inverter IDX(s), comma-separated** mezőben kell megadni.

| Beállítás | Mérő és további termelés |
|---|---|
| Üres | Fronius saját hálózati mérési adata, ha elérhető |
| `376` | Külső P1 mérő |
| `376,433` | P1 mérő és egy további inverter |
| `433,376` | Azonos konfiguráció, eltérő sorrend |
| `376,433,520` | P1 mérő és két további inverter |
| `433` | Fronius saját hálózati mérési adata és egy további inverter |

A számok példaértékek. Legfeljebb egy kétirányú energiamérőt adj meg. A többször megadott IDX-eket és az aktuális pluginpéldány saját termelési eszközeit a plugin figyelmen kívül hagyja. További fizikai inverterenként csak egy AC termelési eszközt válassz; ne adj meg olyan összesített termelési eszközt, amely már tartalmazza a monitorozott inverter termelését.

A külső mérő elsőbbséget élvez a saját mérővel szemben. Ha csak további inverterek vannak megadva, a Fronius saját hálózati teljesítményadata használható, ha elérhető. Hibás vagy elérhetetlen konfigurált külső eszköz esetén a mérő és az arányszámok frissítése nem történik meg; nincs észrevétlen átváltás másik mérőre.

A további inverterek teljesítménye kizárólag a rendszerszintű arányszámokban (62–63. Unit) szerepel, nem adódik hozzá a monitorozott inverter termelési számlálójához vagy történeti statisztikáihoz. A korábbi `FV_POWER` eszköz az egyedi inverter helyett a teljes telephely termelését is mutathatja.

#### Fontos mérési feltételek

Az összes bevont termelőnek és fogyasztónak a közös hálózati mérő mérési határán belül kell lennie. A külön mérővel rendelkező áramkörök, például a külön H-tarifás fogyasztók nem kerülnek automatikusan a számításba. Az eltérő adatfrissítési időpontok gyors teljesítményváltozás esetén átmeneti pontatlanságot okozhatnak. Ha a visszatáplálás meghaladja a számított összes termelést, az arányszámok időtúllépéses állapotot kapnak.

### Főbb funkciók

- Helyi HTTP vagy HTTPS Solar API-kommunikáció, felhőfüggetlen működés.
- Automatikus inverterazonosítás és sorozatszám-védelem.
- Pillanatnyi és kumulált napelemes termelés.
- Napi, havi és éves termelés a Domoticz előzményeiből.
- AC feszültség, áramerősség és hálózati frekvencia.
- Látszólagos teljesítmény és számított teljesítménytényező.
- Egy- és háromfázisú mérések az API támogatásától függően.
- Legfeljebb négy MPPT bemenet feszültsége, áramerőssége és számított teljesítménye az elérhető adatoktól függően.
- Számított pillanatnyi inverterhatásfok.
- Inverter típusa, sorozatszáma, névleges teljesítménye, állapota és hibakódja.
- Datamanager típusa, hardver- és firmware-verziója, azonosítója és API-verzió.
- Saját hálózati teljesítményadat és alternatív Domoticz P1 okosmérő támogatása.
- Gyártófüggetlen további inverterek integrációja.
- Pillanatnyi saját felhasználási és önellátottsági arányszám.
- 42 eszközdefiníció és hét alapértelmezett dashboard-kedvenc új telepítéskor.
- Automatikus nyelvválasztás angol tartaléknyelvvel.
- Beállítható frissítési időköz és naplózási szint.
- Felismert korábbi termelési eszközök megőrzése és védelem a csökkenő energiaszámláló ellen.

### Az inverter megkeresése a helyi hálózaton

Az inverternek vagy a Datamanagernek elérhetőnek kell lennie a Domoticz szerverről. Ellenőrizd a router DHCP-klienslistáját. Szükség esetén keresd meg a saját helyi hálózatodon a HTTP/HTTPS szolgáltatást nyújtó eszközöket:

```bash
nmap -p 80,443 --open 192.168.1.0/24
```

A példában szereplő hálózati tartományt helyettesítsd a sajátoddal. Ellenőrizd a Solar API-t böngészővel vagy curl segítségével:

```bash
curl 'http://192.168.1.100/solar_api/v1/GetInverterInfo.cgi'
```

A példa IP-címe helyett az inverter tényleges címét add meg. Kompatibilis végpont esetén sikeres API-állapotot és inverterinformációkat tartalmazó JSON-válasz érkezik. Ha az inverter igényli, engedélyezd a helyi Solar API-hozzáférést. HTTPS esetén a megfelelő portot és a Python által megbízhatónak tekintett tanúsítványt használj; a plugin nem kapcsolja ki a tanúsítványellenőrzést.

### FONTOS – Az inverter IP-címének rögzítése

> **Az inverter számára állandó helyi IP-címet kell biztosítani, lehetőleg statikus DHCP-bérlettel.**

OpenWrt környezetben: **Hálózat → DHCP és DNS → Statikus bérletek**. Az inverter API-portját és a Domoticz HTTP-portját ne tedd elérhetővé az internet felől.

### Rendszerkövetelmények

- Domoticz Python plugin támogatással és JSON API-hozzáféréssel.
- Fronius inverter elérhető helyi Solar API-val.
- Helyi hálózati kapcsolat és rögzített inverter IP-cím.
- Opcionálisan kompatibilis saját hálózati mérés vagy Domoticz P1 mérő az energetikai arányszámokhoz.
- Git a Git-alapú telepítéshez és frissítéshez.

A plugin a Python szabványos könyvtárait használja, további Python-csomagok telepítése nem szükséges.

### Telepítés

Lépj be a Domoticz pluginok könyvtárába:

```bash
cd /path/to/domoticz/plugins
```

Szélessáv OpenWrt Okos Otthon firmware esetén:

```bash
cd /lib/domoticz/plugins
```

Klónozd ezt a repositoryt a GitHub **Code** gombja alatt található URL használatával:

```bash
git clone <repository-url> Domoticz-Fronius
```

A `<repository-url>` helyére a tényleges HTTPS klónozási URL-t írd a parancs futtatása előtt. Alternatív megoldásként csomagold ki a repositoryt egyetlen plugin-alkönyvtárba, amely a `plugin.py` és a mellékelt nyelvi fájlokat tartalmazza. Indítsd újra a Domoticzot.

**Meglévő Fronius HTTP telepítés esetén:** második példány telepítése előtt olvasd el az átállásról szóló fejezetet.

### Beállítás

A Domoticz **Beállítás → Hardver** menüpontjában válaszd ki a **Fronius inverter extended** hardvertípust.

| Paraméter | Leírás | Alapértelmezett érték |
|---|---|---|
| Domoticz IP Address | Domoticz szerver címe | 127.0.0.1 |
| Port | Domoticz HTTP-port | 8080 |
| Username | Domoticz felhasználónév, ha szükséges | Üres |
| Password | Domoticz jelszó, ha szükséges | Üres |
| Inverter IP Address | Az inverter rögzített helyi IP-címe | Kötelező |
| Inverter port | Solar API-port | 80 |
| P1 or additional inverter IDX(s), comma-separated | Külső mérő és/vagy további inverterek eszköz-IDX-ei | Üres |
| Protocol | Az inverter HTTP vagy HTTPS protokollja | HTTP |
| Update cycle minutes | Frissítési időköz, legalább 1 perc | 1 |
| Logging Level | Normal, Verbose vagy Debug lehetőségek | Normal |

A Domoticz API az előzmények, a külső eszközök és a dashboard-kedvencek kezeléséhez szükséges. A Protocol beállítás kizárólag az inverterre vonatkozik; a Domoticz API-kapcsolat HTTP-t és szükség esetén Basic hitelesítést használ. Megbízható helyi hálózaton használd.

#### A külső eszközök IDX-azonosítóinak megkeresése

A **Beállítás → Eszközök** menüpontban másold ki az összetett P1 villamosenergia-mérő, illetve a további inverterek AC termelési eszközeinek IDX-azonosítóit. Ne a hardverazonosítót, Unit-számot vagy külön tarifa- és fázismérési eszközöket használd. HomeWizard esetén az összetett eszközt válaszd (általában Total power usage vagy Áram).

```bash
curl -s 'http://127.0.0.1:8080/json.htm?type=command&param=getdevices&rid=376' | python3 -m json.tool
```

A példa megbízható helyi API-hozzáférést feltételez. Ellenőrizd a fent ismertetett JSON-mezőket.

### Kezelőfelület – Dashboard

Első létrehozásukkor az alábbi eszközök automatikusan kedvencek lesznek:

| Unit | Eszköz |
|---:|---|
| 6* | Napelemes termelés |
| 23 | Inverter állapota |
| 25 | Napi termelés |
| 26 | Havi termelés |
| 27 | Éves termelés |
| 62 | Saját felhasználás aránya |
| 63 | Önellátottság aránya |

*Új telepítéskor előnyben részesített korábbi Unit-szám; meglévő telepítésnél eltérhet. A meglévő kedvenceket a plugin nem írja felül. A vételezett és visszatáplált teljesítmény manuálisan hozzáadható a dashboardhoz. Mérő nélkül az arányszámok nem szolgáltatnak értelmezhető adatot.

### Elérhető eszközök

| Unit | Eszköz | Mértékegység |
|---:|---|---|
| 1 | MPPT 1 áramerősség | A |
| 2 | AC áramerősség | A |
| 3 | Hálózati frekvencia | Hz |
| 4 | AC feszültség | V |
| 5 | MPPT 1 feszültség | V |
| 6 | Napelemes termelés | W / kWh |
| 20 | Inverter típusa | Szöveg |
| 21 | Inverter sorozatszáma | Szöveg |
| 22 | Inverter névleges teljesítménye | W |
| 23 | Inverter állapota | Riasztás |
| 24 | Inverter hibakódja | Szöveg |
| 25 | Napi termelés | kWh |
| 26 | Havi termelés | kWh |
| 27 | Éves termelés | kWh |
| 28 | Látszólagos teljesítmény | VA |
| 30 | Teljesítménytényező | cos φ |
| 31 | Feszültség L1 | V |
| 32 | Feszültség L2 | V |
| 33 | Feszültség L3 | V |
| 34 | Áramerősség L1 | A |
| 35 | Áramerősség L2 | A |
| 36 | Áramerősség L3 | A |
| 37 | MPPT 1 teljesítmény | W |
| 38 | MPPT 2 feszültség | V |
| 39 | MPPT 2 áramerősség | A |
| 40 | MPPT 2 teljesítmény | W |
| 41 | MPPT 3 feszültség | V |
| 42 | MPPT 3 áramerősség | A |
| 43 | MPPT 3 teljesítmény | W |
| 44 | MPPT 4 feszültség | V |
| 45 | MPPT 4 áramerősség | A |
| 46 | MPPT 4 teljesítmény | W |
| 50 | Datamanager típusa | Szöveg |
| 51 | Datamanager hardververziója | Szöveg |
| 52 | Datamanager firmware-verziója | Szöveg |
| 53 | Datamanager azonosítója | Szöveg |
| 54 | API-verzió | Szöveg |
| 55 | Inverter hatásfoka | % |
| 60 | Vételezett teljesítmény | W |
| 61 | Visszatáplált teljesítmény | W |
| 62 | Saját felhasználás aránya | % |
| 63 | Önellátottság aránya | % |

Az 1–6. Unit az előnyben részesített korábbi pozíció; a plugin a meglévő DeviceID-ket keresi meg először, majd szükség esetén az 1–19. tartomány szabad helyeit használja. A 20–63. Unit a bővített eszközök tartománya, kihagyásokkal a későbbi funkciók számára. A 60–63. Unit a hálózati mérésektől függ. Egyes eszközök nulla vagy `-` értéket mutathatnak, ha az opcionális API-mezők hiányoznak.

### Termelési statisztikák és adatmegőrzés

A 25–27. Unit a napi, aktuális naptári havi és aktuális naptári éves termelést mutatja. A napi érték a termelési eszköz `CounterToday` mezőjéből származik. A havi és éves érték a Domoticz számlálógrafikonjának korábbi napi adataiból (`range=year`, `v` mező), valamint a mai termelésből készül. A hiányzó napokat a plugin nem rekonstruálja és nem becsüli meg; hiányos előzmények esetén az összesítés is hiányos. Az élettartam-termelés nem azonos az éves termeléssel.

A plugin elsődlegesen az `F_PAC`, ennek hiányában az `FV_POWER` termelési eszközt használja. Az aktuális termelés forrása a `PAC` és `TOTAL_ENERGY`, tartalék adatforrásként a PowerFlow `P` és `E_Total` mezői. A korábbi `FV_POWER` eszköz elsődlegesen a telephelyszintű értékeket használja, ha elérhetők. Hiányzó vagy negatív kumulált energiaadat esetén lehetőség szerint megmarad a korábbi számláló; a csökkenő számlálóérték frissítése elmarad. A felismert sorozatszám megváltozásakor a plugin az előzmények védelmében leállítja a frissítést.

Az új numerikus eszközök kezdőértéke nulla, a szöveges eszközöké `-`. A meglévő, nem üres értékeket a plugin induláskor nem nullázza. A hiányzó opcionális mezők nulla vagy `-` értékkel és `TimedOut=0` állapottal frissülnek; ez nem igazolja a tényleges nulla mérést. Valódi kommunikációs hiba esetén az érintett eszközök korábbi értékei megmaradhatnak időtúllépéses jelzéssel. A történeti adatok vagy a napi számláló hiánya szintén időtúllépést okozhat a termelési statisztikáknál.

### Az energetikai mutatók értelmezése

A számítások akkumulátor nélküli rendszerekre érvényesek, pillanatnyi AC termeléssel, nem kumulált energiaértékekkel:

```text
Összes napelemes termelés = Saját inverter AC termelése + További inverterek AC termelése
Fogyasztás = Összes napelemes termelés + Vételezés − Visszatáplálás
Saját felhasználás = Összes napelemes termelés − Visszatáplálás
Saját felhasználás aránya = Saját felhasználás / Összes napelemes termelés × 100
Önellátottság aránya = Saját felhasználás / Fogyasztás × 100
```

Az első arányszám megmutatja, hogy a megtermelt napelemes teljesítmény mekkora részét használjuk fel helyben. A második megmutatja, hogy a pillanatnyi fogyasztás mekkora részét fedezi a saját termelés. A fogyasztás és a helyben felhasznált teljesítmény köztes számítási érték, nem önálló eszköz. Nulla nevező esetén az arányszám nulla.

| Mérési adat | Napelemes többlet | Nem elegendő termelés |
|---|---:|---:|
| Saját inverter termelése | 3000 W | 600 W |
| További inverter termelése | 2000 W | 400 W |
| Összes termelés | 5000 W | 1000 W |
| Fogyasztás | 2000 W | 4000 W |
| Hálózati vételezés | 0 W | 3000 W |
| Hálózati visszatáplálás | 3000 W | 0 W |
| Saját felhasználás | 2000 W | 1000 W |
| Saját felhasználás aránya | 40% | 100% |
| Önellátottság aránya | 100% | 25% |

Ezek pillanatnyi üzemi mutatók, nem napi, havi vagy éves energetikai arányszámok.

#### Inverter hatásfoka

```text
MPPT teljesítmény = Feszültség × Áramerősség
DC bemeneti teljesítmény = Az elérhető MPPT teljesítmények összege (1–4)
Inverter hatásfoka = AC kimeneti teljesítmény / DC bemeneti teljesítmény × 100
```

A számításhoz érvényes MPPT-adatok, pozitív DC bemeneti teljesítmény, a számított DC teljesítményt meg nem haladó AC kimeneti teljesítmény és az akkumulátor hiányának igazolása szükséges. A feltételek hiányában az érték nulla. A teljesen hiányzó MPPT-csatornák befolyásolhatják a pontosságot. A kijelzett érték tájékoztató jellegű, nem hitelesített hatásfokmérés. Az összes DC teljesítmény nem jelenik meg külön eszközként.

### Inverterállapot és hibakód figyelése

A 23. Unit Domoticz Alert típusú eszköz, amely az inverter által közölt üzemi állapotot mutatja. A 7-es állapotkód működést jelez; a 13-as kód vagy a Sleeping állapot Éjszakai készenlétként jelenhet meg. Kommunikációs hiba esetén Kommunikációs hiba állapot jelenik meg. A 24. Unit külön mutatja az inverter hibakódját, amelynek jelentését a gyártói dokumentáció alapján kell értelmezni. A nem nulla hibakód ebben a verzióban nem vált ki automatikusan kritikus riasztást.

Az éjszakai készenlét az API állapotadatán alapul, nem a napkelte és napnyugta számításán. Ha az inverter éjszaka elérhetetlenné válik, a plugin nem feltételez nulla termelést. Érvényes külső P1-adatok esetén a hálózati értékek frissítése folytatódhat, de az arányszámokhoz érvényes invertertermelés szükséges. Automatizálás előtt ellenőrizd az adatfrissítési időpontot és az időtúllépéses állapotot.

### Integráció az okos otthon automatizálási rendszerével

A szabványos Domoticz eszközök felhasználhatók napelemes többlet alapján történő hőszivattyú-vezérléshez, használati melegvíz készítéséhez, elektromos gépjármű töltéséhez és időben rugalmas fogyasztók ütemezéséhez. A plugin monitorozási adatokat biztosít; a berendezések vezérléséhez megfelelő automatizálási szabályok vagy külön vezérlőpluginok szükségesek. Csak ellenőrzött, friss mérési adatokat használj megfelelő védelmi feltételekkel.

### Támogatott nyelvek

A fordítási fájlok elnevezése `fronius_translate_<nyelvkód>.json`. A plugin automatikusan a Domoticzban beállított nyelvet választja, hiányzó vagy olvashatatlan nyelvi fájl esetén angolra vált, hiányzó fordítási kulcs esetén pedig az eredeti szöveget használja. A meglévő eszközök neve nem változik automatikusan. Az elérhető nyelvek köre a repositoryban mellékelt fájloktól függ.

### Frissítés és átállás az eredeti Fronius HTTP pluginról

Meglévő Git-alapú telepítés esetén lépj be a tényleges plugin-könyvtárba, majd futtasd:

```bash
git pull
```

Indítsd újra a Domoticzot. A fent ismertetett alapértelmezett telepítés könyvtára a Szélessáv firmware esetén `/lib/domoticz/plugins/Domoticz-Fronius`.

A plugin megtartja az eredeti `FroniusHttp` hardverkulcsot, és felismeri a korábbi `F_IDC`, `F_IAC`, `F_FAC`, `F_UAC`, `F_UDC`, `F_PAC` és `FV_POWER` DeviceID-ket. Az IDX-azonosítók és mérési előzmények megőrzése érdekében ne töröld a meglévő hardvert vagy annak eszközeit.

1. Készíts biztonsági mentést a Domoticz adatbázisáról és a meglévő plugin könyvtáráról.
2. Állítsd le a Domoticzot, és a meglévő könyvtárban cseréld le a régi pluginfájlokat az újakra, a nyelvi fájlokkal együtt. Ne telepíts két azonos hardverkulcsú plugint.
3. Indítsd újra a Domoticzot, és ellenőrizd a meglévő hardverbeállításokat, különösen a Mode1–Mode6 mezőket (invertercím, port, külső IDX-lista, protokoll, frissítési időköz és naplózás).
4. Ellenőrizd az eredeti termelési eszköz IDX-azonosítóját, kumulált számlálóját és történeti grafikonjait, mielőtt az új statisztikákat használod.

A bővített eszközök a kijelölt szabad Unit-pozíciókban jönnek létre, 20-tól kezdődően. Az ezeken a helyeken található, nem kompatibilis DeviceID-jű eszközöket a normál frissítés nem írja felül. Az átállás kompatibilis korábbi telepítésekhez készült; a biztonsági mentés törlése előtt ellenőrizd az eredményt. Eltérő sorozatszámú vagy alacsonyabb számlálóértékű fizikai csereinverterhez külön migrációs eljárás szükséges.

### Hibakeresés

**Az inverter nem található:** ellenőrizd az IP-címet, portot, protokollt, a Solar API engedélyezését és a GetInverterInfo választ. A végpontnak pontosan egy invertert kell visszaadnia. Szükség esetén ismételd meg a tesztet termelési időszakban.

**A termelés elérhető, de az arányszámok hiányoznak vagy nullák:** ellenőrizd a P1 IDX-listát, a szükséges JSON-mezőket, LastUpdate időbélyegeket, a saját P_Grid adatot és az akkumulátor felismerését. A mérési határon belüli minden inverter pontosan egyszer szerepeljen.

**A havi vagy éves termelés túl alacsony:** ellenőrizd az eredeti termelési eszköz CounterToday értékét és napi számlálógrafikonját. A hiányos Domoticz-előzményeket a plugin nem tudja rekonstruálni.

**Leállt a frissítés vagy nem növekszik a számláló:** ellenőrizd a naplóban a megváltozott sorozatszámot, csökkenő energiaszámlálót, érvénytelen DeviceID-t és API-hibákat. Ne nullázd a számlálót pusztán a figyelmeztetések megszüntetése érdekében.

Szükség esetén kapcsold be a Verbose vagy Debug naplózást. Az API-kérések időtúllépési határa kérésenként öt másodperc; hiba után korábbi értékek maradhatnak láthatók.

### Hibabejelentések

Kérjük megadni az inverter típusát, firmware/Datamanager verzióját, a mérő típusát és kiválasztott adatforrását, a plugin és a Domoticz verzióját, valamint a kapcsolódó naplóbejegyzéseket. Közzététel előtt távolítsd el a hitelesítési adatokat, sorozatszámokat és egyéb érzékeny információkat. A hibabejelentéseket és fejlesztési javaslatokat a repository Issues menüpontjában várjuk.

### A projektről

A plugin a **Szélessáv Okos Otthon** projekt részeként készül, amelynek célja a gyártófüggetlen, helyben működő, felhőszolgáltatásoktól független otthonautomatizálás megvalósítása OpenWrt és Domoticz környezetben.

- Weboldal: https://www.szelessavmuhely.hu/hu/
- A plugin weboldala: https://www.szelessavmuhely.hu/hu/fronius_inverter
- GitHub: https://github.com/szelessavalapitvany

### Licenc

A vonatkozó licencfeltételeket a repository LICENSE fájlja tartalmazza. A plugin független közösségi fejlesztés, nem a Fronius hivatalos terméke vagy integrációja.# Fronius inverter extended for Domoticz

[English](#english) | [Magyar](#magyar)

![Version](https://img.shields.io/badge/version-0.1.0-blue)
![Release date](https://img.shields.io/badge/release-2026--12--15-blue)
![Devices](https://img.shields.io/badge/devices-42-blue)
![Local API](https://img.shields.io/badge/API-Fronius%20Solar%20API-green)
![P1 Smart Meter](https://img.shields.io/badge/P1%20Smart%20Meter-supported-green)
![Multi-inverter](https://img.shields.io/badge/multi--inverter-supported-green)
![Cloud](https://img.shields.io/badge/cloud-not%20required-green)

---

## English

### Overview

Fronius inverter extended is a Python plugin for Domoticz that monitors Fronius solar inverters through the local Fronius Solar API without requiring cloud services or a Solar.web account for monitoring.

The plugin automatically identifies the inverter and retrieves production, electrical measurements, operating status and Datamanager information. Daily, monthly and annual production statistics are calculated from Domoticz history.

A compatible existing Domoticz P1 Smart Meter can be used instead of the native Fronius meter for instantaneous grid measurements. Additional inverters of any manufacturer can be included in the system-wide self-consumption and self-sufficiency calculations.

Developed by the **Szélessáv Foundation** as part of the Szélessáv Smart Home project.

### Important – Energy monitoring capabilities

| Function | Inverter only | Fronius meter via PowerFlow | Domoticz P1 meter |
|---|:---:|:---:|:---:|
| Instantaneous and cumulative solar production | Yes | Yes | Yes |
| Daily, monthly and annual production | Yes | Yes | Yes |
| Electrical measurements and inverter status | Yes | Yes | Yes |
| MPPT monitoring and calculated efficiency | Conditional | Conditional | Conditional |
| Instantaneous grid import and export | No | Yes | Yes |
| Self-consumption and self-sufficiency ratios | No | Conditional | Conditional |

A dedicated meter is not necessary for inverter monitoring. Grid measurements require either valid native `P_Grid` data or a compatible external bidirectional meter. Ratios require valid production data and confirmed absence of battery storage.

All 42 device definitions are created on a clean installation, even when some measurements are unavailable. Zero or previously recorded values must not automatically be interpreted as valid measurements. Available measurements depend on the inverter model, firmware and Solar API implementation.

### Compatibility and current limitations

Version 0.1.0 is an initial test release. A compatible local Solar API is required. Only one inverter per API endpoint is supported; separate endpoints may be configured as separate hardware instances. Other inverters can be included via Domoticz production devices. A verified model compatibility list is not yet available.

Native Fronius Smart Meter support is limited to instantaneous grid power from PowerFlow. Detailed meter measurements, cumulative and daily grid energy counters, reactive power, inverter temperature, operating hours and battery monitoring are not implemented. Household consumption and locally consumed solar power are calculated internally but are not exposed as separate devices in this version. Battery storage is detected where the API provides the relevant information; ratios and efficiency are set to zero when storage absence cannot be confirmed or battery power is nonzero.

### Alternative P1 Smart Meter and multiple inverter support

Compatible ADA P1 and HomeWizard P1 integrations can provide grid measurements if their combined electricity device exposes the required fields.

Related projects:

- [HomeWizard Wi-Fi P1 Meter Extended](https://github.com/szelessavalapitvany/HomeWizard-Wifi-p1-plugin-Extended)
- [ADA P1 Meter for Domoticz](https://github.com/szelessavalapitvany/ADA_P1_meter_for_Domoticz)

#### Device recognition and required measurements

External devices are queried through `type=command&param=getdevices&rid=IDX`. Recognition is based on JSON fields, not manufacturer or hardware type.

| JSON field | Bidirectional meter | Additional inverter |
|---|---|---|
| Usage | Required: import power | Required: AC production power |
| UsageDeliv | Required: export power | Must be absent |
| Counter | Required | Not required |
| CounterDeliv | Required | Must be absent |
| CounterToday | Not required | Required |
| LastUpdate | Required | Required |

Power values may be expressed in W or kW (including Watt, Watts, Kilowatt and Kilowatts); unitless values are treated as W. Disabled or timed-out devices are rejected. Measurements older than the greater of 300 seconds or three update intervals are rejected, as are timestamps more than 60 seconds in the future.

#### Configuration examples

Enter the device IDX values in **P1 or additional inverter IDX(s), comma-separated**.

| Configuration | Meter source and additional production |
|---|---|
| Empty | Native Fronius grid measurement, if available |
| `376` | External P1 meter |
| `376,433` | P1 meter and one additional inverter |
| `433,376` | Same configuration, different order |
| `376,433,520` | P1 meter and two additional inverters |
| `433` | Native Fronius grid measurement and one additional inverter |

The numbers are illustrative. Configure at most one bidirectional meter. Duplicate IDX values and the current instance's own production devices are ignored. Select only one AC production device per additional physical inverter; do not select aggregated production that already includes the monitored inverter.

The external meter takes precedence over native measurements. When only additional inverters are configured, native grid power is used if available. Invalid or unavailable configured external devices prevent the meter/ratio update; the plugin does not silently fall back to another source.

Additional inverter power is used only for the system-wide ratios (Units 62–63). It is not added to the monitored inverter's production counter or historical statistics. An existing legacy `FV_POWER` device may report site-level production rather than individual inverter production.

#### Important measurement considerations

All included production devices and loads must be within the same grid meter measurement boundary. Separately metered circuits, such as a dedicated heating tariff, are not automatically included. Different measurement timestamps can cause temporary discrepancies, particularly during rapid power changes. If export exceeds the calculated total production, the ratios are marked timed out.

### Main features

- Local HTTP or HTTPS Solar API communication and cloud-independent operation.
- Automatic inverter identification and serial number protection.
- Instantaneous and cumulative solar production.
- Daily, monthly and annual production from Domoticz history.
- AC voltage, current and network frequency.
- Apparent power and calculated power factor.
- Single-phase and three-phase measurements, depending on API support.
- Voltage, current and calculated power for up to four MPPT inputs, depending on available measurements.
- Calculated instantaneous inverter efficiency.
- Inverter model, serial number, rated power, status and error code.
- Datamanager product ID, hardware version, firmware version, identifier and API version.
- Native grid power and alternative Domoticz P1 Smart Meter support.
- Manufacturer-independent additional inverter integration.
- Instantaneous self-consumption and self-sufficiency ratios.
- 42 device definitions and seven default dashboard favorites on a clean installation.
- Automatic language selection with English fallback.
- Configurable update interval and logging level.
- Preservation of recognized legacy production devices and protection against decreasing energy counters.

### Finding your inverter on the local network

The inverter or Datamanager must be reachable from the Domoticz server. Check your router's DHCP client list for its IP address. If necessary, scan your own local network for HTTP/HTTPS services:

```bash
nmap -p 80,443 --open 192.168.1.0/24
```

Replace the example network with your own. Verify the Solar API using a browser or curl:

```bash
curl 'http://192.168.1.100/solar_api/v1/GetInverterInfo.cgi'
```

Replace the example IP with the actual address. A compatible endpoint should return JSON inverter information with a successful API status. Ensure that local Solar API access is enabled if your inverter requires it. For HTTPS use the configured port and a certificate trusted by Python; certificate validation is not disabled by the plugin.

### IMPORTANT – Assign a fixed IP address

> **Configure a permanent local IP address for the inverter, preferably using a static DHCP reservation.**

On OpenWrt: **Network → DHCP and DNS → Static Leases**. Do not expose the inverter API or Domoticz HTTP port to the internet.

### Requirements

- Domoticz with Python plugin support and access to its JSON API.
- A Fronius inverter with an accessible local Solar API.
- Local network connectivity and a fixed inverter IP address.
- Optional compatible native grid measurement or Domoticz P1 meter for energy ratios.
- Git for Git-based installation and updates.

The plugin uses standard Python libraries and does not require additional Python packages.

### Installation

Navigate to the Domoticz plugins directory:

```bash
cd /path/to/domoticz/plugins
```

For the Szélessáv OpenWrt Smart Home firmware:

```bash
cd /lib/domoticz/plugins
```

Clone this repository using the URL shown under the GitHub **Code** button:

```bash
git clone <repository-url> Domoticz-Fronius
```

Replace `<repository-url>` with the actual HTTPS clone URL before running the command. Alternatively, extract the repository into a single plugin subdirectory containing `plugin.py` and the supplied translation files. Restart Domoticz.

**Existing Fronius HTTP installations:** read the migration section below before installing a second copy.

### Configuration

Open **Setup → Hardware** in Domoticz and select **Fronius inverter extended**.

| Parameter | Description | Default |
|---|---|---|
| Domoticz IP Address | Domoticz server address | 127.0.0.1 |
| Port | Domoticz HTTP port | 8080 |
| Username | Domoticz username, if required | Empty |
| Password | Domoticz password, if required | Empty |
| Inverter IP Address | Fixed local inverter address | Required |
| Inverter port | Solar API port | 80 |
| P1 or additional inverter IDX(s), comma-separated | External meter and/or inverter device IDX values | Empty |
| Protocol | Inverter HTTP or HTTPS | HTTP |
| Update cycle minutes | Update interval, minimum 1 minute | 1 |
| Logging Level | Normal, Verbose or Debug options | Normal |

Domoticz API access is required for history, external devices and dashboard favorites. The Protocol option applies only to the inverter; the Domoticz API connection uses HTTP and optionally Basic authentication. Use trusted local network access.

#### Finding external device IDX values

Open **Setup → Devices** and copy the IDX of the combined P1 electricity device or each additional inverter's AC production device. Do not use the hardware ID, Unit number or separate tariff/phase sensors. In HomeWizard, select the combined device (typically Total power usage or Electricity).

```bash
curl -s 'http://127.0.0.1:8080/json.htm?type=command&param=getdevices&rid=376' | python3 -m json.tool
```

This example assumes trusted local API access. Check the required JSON fields above.

### Dashboard

The following devices are marked as favorites when first created:

| Unit | Device |
|---:|---|
| 6* | Solar production |
| 23 | Inverter status |
| 25 | Daily solar production |
| 26 | Monthly solar production |
| 27 | Yearly solar production |
| 62 | Self-consumption ratio |
| 63 | Self-sufficiency ratio |

*Preferred legacy Unit on a clean installation; existing installations may use a different Unit. Existing favorites are not overwritten. Grid import and export devices may be added manually. Without a meter, the ratios do not provide meaningful values.

### Available devices

| Unit | Device | Unit of measurement |
|---:|---|---|
| 1 | MPPT 1 current | A |
| 2 | AC current | A |
| 3 | Network frequency | Hz |
| 4 | AC voltage | V |
| 5 | MPPT 1 voltage | V |
| 6 | Solar production | W / kWh |
| 20 | Inverter model | Text |
| 21 | Inverter serial number | Text |
| 22 | Inverter rated power | W |
| 23 | Inverter status | Alert |
| 24 | Inverter error code | Text |
| 25 | Daily solar production | kWh |
| 26 | Monthly solar production | kWh |
| 27 | Yearly solar production | kWh |
| 28 | Apparent power | VA |
| 30 | Power factor | cos φ |
| 31 | Voltage L1 | V |
| 32 | Voltage L2 | V |
| 33 | Voltage L3 | V |
| 34 | Current L1 | A |
| 35 | Current L2 | A |
| 36 | Current L3 | A |
| 37 | MPPT 1 power | W |
| 38 | MPPT 2 voltage | V |
| 39 | MPPT 2 current | A |
| 40 | MPPT 2 power | W |
| 41 | MPPT 3 voltage | V |
| 42 | MPPT 3 current | A |
| 43 | MPPT 3 power | W |
| 44 | MPPT 4 voltage | V |
| 45 | MPPT 4 current | A |
| 46 | MPPT 4 power | W |
| 50 | Datamanager type | Text |
| 51 | Datamanager hardware version | Text |
| 52 | Datamanager firmware version | Text |
| 53 | Datamanager ID | Text |
| 54 | API version | Text |
| 55 | Inverter efficiency | % |
| 60 | Grid import power | W |
| 61 | Grid export power | W |
| 62 | Self-consumption ratio | % |
| 63 | Self-sufficiency ratio | % |

Units 1–6 are preferred legacy positions; existing DeviceIDs are matched before allocating free Units 1–19. Units 20–63 are extended devices with gaps reserved for future functionality. Units 60–63 depend on grid measurements. Some devices remain at zero or `-` when optional API fields are missing.

### Production statistics and data preservation

Units 25–27 represent today's, current calendar month's and current calendar year's production. Today's value is obtained from the production device's `CounterToday`. Monthly and yearly values sum earlier daily records from the Domoticz counter graph (`range=year`, field `v`) and today's value. Missing historical days are not reconstructed or estimated; incomplete history yields incomplete totals. Lifetime energy is not annual production.

The plugin prefers the `F_PAC` production device and falls back to `FV_POWER`. Live production uses `PAC` and `TOTAL_ENERGY`, with PowerFlow `P` and `E_Total` as fallback. The legacy `FV_POWER` device prefers site-level values when available. Missing or negative cumulative energy values retain the previous counter where possible; decreasing counters are rejected. A detected serial number change stops updates to protect existing history.

New numeric devices are initialized to zero and text devices to `-`. Existing nonempty values are not reset at startup. Missing optional fields are refreshed with zero or `-` and `TimedOut=0`; this is not proof of a measured zero. Actual communication failures may mark affected devices timed out while preserving values. Missing history or daily counter data can also cause timeouts on production statistics.

### Understanding the energy indicators

These calculations apply to battery-free systems and use instantaneous AC production, not accumulated energy:

```text
Total solar production = Own inverter AC production + Additional inverter AC production
Consumption = Total solar production + Grid import − Grid export
Self-consumption = Total solar production − Grid export
Self-consumption ratio = Self-consumption / Total solar production × 100
Self-sufficiency ratio = Self-consumption / Consumption × 100
```

The first ratio answers how much of the generated solar power is used locally. The second answers how much of the current consumption is covered by solar production. Consumption and self-consumed power are intermediate calculations, not separate devices. A zero denominator results in a zero ratio.

| Measurement | Solar surplus | Insufficient production |
|---|---:|---:|
| Own inverter production | 3000 W | 600 W |
| Additional inverter production | 2000 W | 400 W |
| Total production | 5000 W | 1000 W |
| Consumption | 2000 W | 4000 W |
| Grid import | 0 W | 3000 W |
| Grid export | 3000 W | 0 W |
| Self-consumed power | 2000 W | 1000 W |
| Self-consumption ratio | 40% | 100% |
| Self-sufficiency ratio | 100% | 25% |

These are instantaneous indicators, not daily, monthly or annual energy ratios.

#### Inverter efficiency

```text
MPPT power = Voltage × Current
DC input power = Sum of available MPPT powers (1–4)
Inverter efficiency = AC output power / DC input power × 100
```

The calculation requires valid MPPT measurements, positive DC input power, AC output within the calculated DC power, and confirmed absence of battery storage. It returns zero if these conditions are not met. Missing entire MPPT channels can affect accuracy. This is an indicative calculation, not a certified efficiency measurement. Total DC power is not published as a separate device.

### Inverter status and error monitoring

Unit 23 is a Domoticz Alert device showing the reported inverter state. Status code 7 indicates running; code 13 or the reported Sleeping state can be displayed as Night standby. A communication failure displays Communication error. Unit 24 displays the reported error code separately; consult the inverter documentation for its meaning. Nonzero error codes do not automatically trigger a critical alert in this version.

Night standby is based on API status, not calculated sunrise or sunset. If the inverter becomes unreachable at night, the plugin does not assume zero production. External P1 grid updates can continue when valid external measurements are available, but ratios require valid inverter production. Check timestamps and timeout status before using measurements in automation.

### Integration with smart home automation

Standard Domoticz devices can be used for solar surplus-based heat pump operation, domestic hot water production, EV charging and scheduling flexible electrical loads. The plugin provides monitoring data only; equipment control requires suitable automation rules or separate control plugins. Use validated, fresh measurements and appropriate safeguards.

### Supported languages

Translation files follow the pattern `fronius_translate_<language>.json`. The plugin automatically selects the Domoticz language, falls back to English if the translation file is missing or unreadable, and uses the original key when a translation is absent. Existing device names are not automatically renamed. The available languages depend on the files included in the repository.

### Updating and migrating from the original Fronius HTTP plugin

For an existing Git installation, navigate to the actual plugin directory and run:

```bash
git pull
```

Restart Domoticz. For the default installation described above, the directory is `/lib/domoticz/plugins/Domoticz-Fronius` on the Szélessáv firmware.

The plugin retains the original hardware key `FroniusHttp` and recognizes legacy DeviceIDs `F_IDC`, `F_IAC`, `F_FAC`, `F_UAC`, `F_UDC`, `F_PAC` and `FV_POWER`. To retain IDX values and measurement history, do not delete the existing hardware or its devices.

1. Back up the Domoticz database and existing plugin directory.
2. Stop Domoticz and replace the old plugin files in the existing directory with the new files, including translations. Do not install two plugins with the same hardware key.
3. Restart Domoticz and verify the existing hardware settings, especially Mode1–Mode6 (inverter address, port, external IDX list, protocol, interval and logging).
4. Confirm the original production device IDX, cumulative counter and historical graphs remain unchanged before relying on new statistics.

Extended devices are created in unused designated Units starting at 20. Existing incompatible DeviceIDs at these positions are not overwritten during normal updates. The migration is intended for compatible legacy installations; verify the result before removing any backup. A replacement physical inverter with a different serial or lower counter requires a separate migration strategy.

### Troubleshooting

**Inverter not detected:** verify IP address, port, protocol, Solar API enablement and the GetInverterInfo response. The endpoint must report exactly one inverter. Repeat during production hours if necessary.

**Production available but ratios missing or zero:** check the P1 IDX list, required JSON fields, LastUpdate timestamps, native P_Grid data and battery detection. Confirm that all inverters within the meter boundary are included exactly once.

**Monthly or yearly production too low:** check the original production device's CounterToday and daily counter graph. Incomplete Domoticz history cannot be reconstructed by this plugin.

**Updates stopped or counters not increasing:** inspect logs for changed serial number, decreasing energy counter, invalid DeviceID or API failures. Do not reset counters merely to suppress warnings.

Enable Verbose or Debug logging if needed. API requests have a five-second timeout per request; old values may remain visible after failures.

### Reporting issues

Please include inverter model, firmware/Datamanager version, meter type and selected source, plugin and Domoticz versions, and relevant logs. Remove credentials, serial numbers and other sensitive information before publishing. Submit reports through the Issues tab of this repository.

### Project information

The plugin is developed as part of the **Szélessáv Smart Home** project, focusing on manufacturer-independent, local and cloud-independent home automation with OpenWrt and Domoticz.

- Website: https://www.szelessavmuhely.hu/en/
- GitHub: https://github.com/szelessavalapitvany

### License

See the repository's LICENSE file for the applicable license terms. This is an independent community-developed plugin, not an official Fronius product or integration.

---

## Magyar

### Áttekintés

A Fronius inverter extended egy Domoticz Python plugin, amely a Fronius napelemes inverterek helyi Solar API-ján keresztül biztosítja a termelési és energetikai adatok monitorozását. A monitorozáshoz nincs szükség felhőszolgáltatásra vagy Solar.web felhasználói fiókra.

A plugin automatikusan azonosítja az invertert, lekérdezi a termelési adatokat, a villamos mérési és üzemi paramétereket, valamint a Datamanager információit. A napi, havi és éves termelési statisztika a Domoticz történeti adataiból készül.

A Fronius saját mérője helyett a Domoticz rendszerben már rendelkezésre álló kompatibilis P1 okosmérő is használható a pillanatnyi hálózati mérésekhez. A saját felhasználás és az önellátottság rendszerszintű számításába tetszőleges gyártójú további inverterek is bevonhatók.

A fejlesztést a **Szélessáv Közhasznú Alapítvány** végzi a Szélessáv Okos Otthon projekt keretében.

### Fontos – Az energetikai monitorozás lehetőségei

| Funkció | Csak inverter | Fronius mérő PowerFlow adatokkal | Domoticz P1 mérő |
|---|:---:|:---:|:---:|
| Pillanatnyi és kumulált napelemes termelés | Igen | Igen | Igen |
| Napi, havi és éves termelés | Igen | Igen | Igen |
| Villamos mérési adatok és inverterállapot | Igen | Igen | Igen |
| MPPT monitorozás és számított hatásfok | Feltételes | Feltételes | Feltételes |
| Pillanatnyi hálózati vételezés és visszatáplálás | Nem | Igen | Igen |
| Saját felhasználás és önellátottság aránya | Nem | Feltételes | Feltételes |

Az inverter monitorozásához nem szükséges külön fogyasztásmérő. A hálózati adatokhoz érvényes saját `P_Grid` adat vagy kompatibilis külső kétirányú mérő szükséges. Az arányszámokhoz érvényes termelési adatok és az akkumulátoros tárolás hiányának igazolása szükséges.

Új telepítéskor mind a 42 eszköz létrejön, akkor is, ha egyes mérési adatok nem érhetők el. A nulla vagy korábban rögzített érték nem feltétlenül jelent érvényes aktuális mérést. Az elérhető adatok az inverter típusától, firmware-verziójától és Solar API-jától függenek.

### Kompatibilitás és a jelenlegi verzió korlátozásai

A 0.1.0 az első tesztverzió. Kompatibilis helyi Solar API szükséges. Egy API-végponton keresztül egyetlen inverter kezelhető; külön végponttal rendelkező inverterek külön hardverpéldányként vehetők fel. További inverterek a Domoticz termelési eszközein keresztül vonhatók be. Ellenőrzött típuskompatibilitási lista még nem áll rendelkezésre.

A Fronius Smart Meter támogatása jelenleg a PowerFlow pillanatnyi hálózati teljesítményadatára korlátozódik. A részletes mérőadatok, kumulált és napi hálózati energiaértékek, meddő teljesítmény, inverterhőmérséklet, üzemórák és akkumulátormonitorozás még nem implementált funkciók. A háztartás fogyasztását és a helyben felhasznált napelemes teljesítményt a plugin belsőleg kiszámítja, de ezek még nem jelennek meg önálló eszközként. Az akkumulátor felismerése az API-adatok alapján történik; ha a tároló hiánya nem igazolható, vagy az akkumulátor teljesítménye nem nulla, az arányszámok és a hatásfok nulla értéket kapnak.

### Alternatív P1 okosmérő és több inverter támogatása

A kompatibilis ADA P1 és HomeWizard P1 integrációk hálózati adatforrásként használhatók, ha az összetett villamosenergia-mérő eszközük biztosítja a szükséges mezőket.

Kapcsolódó fejlesztések:

- [HomeWizard Wi-Fi P1 Meter Extended](https://github.com/szelessavalapitvany/HomeWizard-Wifi-p1-plugin-Extended)
- [ADA P1 Meter for Domoticz](https://github.com/szelessavalapitvany/ADA_P1_meter_for_Domoticz)

#### Az eszközök felismerése és a szükséges mérési adatok

A külső eszközök lekérdezése a `type=command&param=getdevices&rid=IDX` API-hívással történik. A felismerés a JSON-mezők, nem a gyártó vagy hardvertípus alapján történik.

| JSON-mező | Kétirányú energiamérő | További inverter |
|---|---|---|
| Usage | Kötelező: vételezett teljesítmény | Kötelező: AC termelési teljesítmény |
| UsageDeliv | Kötelező: visszatáplált teljesítmény | Nem lehet jelen |
| Counter | Kötelező | Nem szükséges |
| CounterDeliv | Kötelező | Nem lehet jelen |
| CounterToday | Nem szükséges | Kötelező |
| LastUpdate | Kötelező | Kötelező |

A teljesítmény W vagy kW egységben adható meg (Watt, Watts, Kilowatt és Kilowatts is elfogadott); egység nélkül W az alapértelmezés. A letiltott vagy időtúllépéses külső eszközök adatait a plugin elutasítja. A 300 másodpercnél vagy a frissítési időköz háromszorosánál régebbi adatok közül a nagyobb határérték érvényes; a több mint 60 másodperccel jövőbeli időbélyeg is érvénytelen.

#### Konfigurációs példák

Az IDX-azonosítókat a **P1 or additional inverter IDX(s), comma-separated** mezőben kell megadni.

| Beállítás | Mérő és további termelés |
|---|---|
| Üres | Fronius saját hálózati mérési adata, ha elérhető |
| `376` | Külső P1 mérő |
| `376,433` | P1 mérő és egy további inverter |
| `433,376` | Azonos konfiguráció, eltérő sorrend |
| `376,433,520` | P1 mérő és két további inverter |
| `433` | Fronius saját hálózati mérési adata és egy további inverter |

A számok példaértékek. Legfeljebb egy kétirányú energiamérőt adj meg. A többször megadott IDX-eket és az aktuális pluginpéldány saját termelési eszközeit a plugin figyelmen kívül hagyja. További fizikai inverterenként csak egy AC termelési eszközt válassz; ne adj meg olyan összesített termelési eszközt, amely már tartalmazza a monitorozott inverter termelését.

A külső mérő elsőbbséget élvez a saját mérővel szemben. Ha csak további inverterek vannak megadva, a Fronius saját hálózati teljesítményadata használható, ha elérhető. Hibás vagy elérhetetlen konfigurált külső eszköz esetén a mérő és az arányszámok frissítése nem történik meg; nincs észrevétlen átváltás másik mérőre.

A további inverterek teljesítménye kizárólag a rendszerszintű arányszámokban (62–63. Unit) szerepel, nem adódik hozzá a monitorozott inverter termelési számlálójához vagy történeti statisztikáihoz. A korábbi `FV_POWER` eszköz az egyedi inverter helyett a teljes telephely termelését is mutathatja.

#### Fontos mérési feltételek

Az összes bevont termelőnek és fogyasztónak a közös hálózati mérő mérési határán belül kell lennie. A külön mérővel rendelkező áramkörök, például a külön H-tarifás fogyasztók nem kerülnek automatikusan a számításba. Az eltérő adatfrissítési időpontok gyors teljesítményváltozás esetén átmeneti pontatlanságot okozhatnak. Ha a visszatáplálás meghaladja a számított összes termelést, az arányszámok időtúllépéses állapotot kapnak.

### Főbb funkciók

- Helyi HTTP vagy HTTPS Solar API-kommunikáció, felhőfüggetlen működés.
- Automatikus inverterazonosítás és sorozatszám-védelem.
- Pillanatnyi és kumulált napelemes termelés.
- Napi, havi és éves termelés a Domoticz előzményeiből.
- AC feszültség, áramerősség és hálózati frekvencia.
- Látszólagos teljesítmény és számított teljesítménytényező.
- Egy- és háromfázisú mérések az API támogatásától függően.
- Legfeljebb négy MPPT bemenet feszültsége, áramerőssége és számított teljesítménye az elérhető adatoktól függően.
- Számított pillanatnyi inverterhatásfok.
- Inverter típusa, sorozatszáma, névleges teljesítménye, állapota és hibakódja.
- Datamanager típusa, hardver- és firmware-verziója, azonosítója és API-verzió.
- Saját hálózati teljesítményadat és alternatív Domoticz P1 okosmérő támogatása.
- Gyártófüggetlen további inverterek integrációja.
- Pillanatnyi saját felhasználási és önellátottsági arányszám.
- 42 eszközdefiníció és hét alapértelmezett dashboard-kedvenc új telepítéskor.
- Automatikus nyelvválasztás angol tartaléknyelvvel.
- Beállítható frissítési időköz és naplózási szint.
- Felismert korábbi termelési eszközök megőrzése és védelem a csökkenő energiaszámláló ellen.

### Az inverter megkeresése a helyi hálózaton

Az inverternek vagy a Datamanagernek elérhetőnek kell lennie a Domoticz szerverről. Ellenőrizd a router DHCP-klienslistáját. Szükség esetén keresd meg a saját helyi hálózatodon a HTTP/HTTPS szolgáltatást nyújtó eszközöket:

```bash
nmap -p 80,443 --open 192.168.1.0/24
```

A példában szereplő hálózati tartományt helyettesítsd a sajátoddal. Ellenőrizd a Solar API-t böngészővel vagy curl segítségével:

```bash
curl 'http://192.168.1.100/solar_api/v1/GetInverterInfo.cgi'
```

A példa IP-címe helyett az inverter tényleges címét add meg. Kompatibilis végpont esetén sikeres API-állapotot és inverterinformációkat tartalmazó JSON-válasz érkezik. Ha az inverter igényli, engedélyezd a helyi Solar API-hozzáférést. HTTPS esetén a megfelelő portot és a Python által megbízhatónak tekintett tanúsítványt használj; a plugin nem kapcsolja ki a tanúsítványellenőrzést.

### FONTOS – Az inverter IP-címének rögzítése

> **Az inverter számára állandó helyi IP-címet kell biztosítani, lehetőleg statikus DHCP-bérlettel.**

OpenWrt környezetben: **Hálózat → DHCP és DNS → Statikus bérletek**. Az inverter API-portját és a Domoticz HTTP-portját ne tedd elérhetővé az internet felől.

### Rendszerkövetelmények

- Domoticz Python plugin támogatással és JSON API-hozzáféréssel.
- Fronius inverter elérhető helyi Solar API-val.
- Helyi hálózati kapcsolat és rögzített inverter IP-cím.
- Opcionálisan kompatibilis saját hálózati mérés vagy Domoticz P1 mérő az energetikai arányszámokhoz.
- Git a Git-alapú telepítéshez és frissítéshez.

A plugin a Python szabványos könyvtárait használja, további Python-csomagok telepítése nem szükséges.

### Telepítés

Lépj be a Domoticz pluginok könyvtárába:

```bash
cd /path/to/domoticz/plugins
```

Szélessáv OpenWrt Okos Otthon firmware esetén:

```bash
cd /lib/domoticz/plugins
```

Klónozd ezt a repositoryt a GitHub **Code** gombja alatt található URL használatával:

```bash
git clone <repository-url> Domoticz-Fronius
```

A `<repository-url>` helyére a tényleges HTTPS klónozási URL-t írd a parancs futtatása előtt. Alternatív megoldásként csomagold ki a repositoryt egyetlen plugin-alkönyvtárba, amely a `plugin.py` és a mellékelt nyelvi fájlokat tartalmazza. Indítsd újra a Domoticzot.

**Meglévő Fronius HTTP telepítés esetén:** második példány telepítése előtt olvasd el az átállásról szóló fejezetet.

### Beállítás

A Domoticz **Beállítás → Hardver** menüpontjában válaszd ki a **Fronius inverter extended** hardvertípust.

| Paraméter | Leírás | Alapértelmezett érték |
|---|---|---|
| Domoticz IP Address | Domoticz szerver címe | 127.0.0.1 |
| Port | Domoticz HTTP-port | 8080 |
| Username | Domoticz felhasználónév, ha szükséges | Üres |
| Password | Domoticz jelszó, ha szükséges | Üres |
| Inverter IP Address | Az inverter rögzített helyi IP-címe | Kötelező |
| Inverter port | Solar API-port | 80 |
| P1 or additional inverter IDX(s), comma-separated | Külső mérő és/vagy további inverterek eszköz-IDX-ei | Üres |
| Protocol | Az inverter HTTP vagy HTTPS protokollja | HTTP |
| Update cycle minutes | Frissítési időköz, legalább 1 perc | 1 |
| Logging Level | Normal, Verbose vagy Debug lehetőségek | Normal |

A Domoticz API az előzmények, a külső eszközök és a dashboard-kedvencek kezeléséhez szükséges. A Protocol beállítás kizárólag az inverterre vonatkozik; a Domoticz API-kapcsolat HTTP-t és szükség esetén Basic hitelesítést használ. Megbízható helyi hálózaton használd.

#### A külső eszközök IDX-azonosítóinak megkeresése

A **Beállítás → Eszközök** menüpontban másold ki az összetett P1 villamosenergia-mérő, illetve a további inverterek AC termelési eszközeinek IDX-azonosítóit. Ne a hardverazonosítót, Unit-számot vagy külön tarifa- és fázismérési eszközöket használd. HomeWizard esetén az összetett eszközt válaszd (általában Total power usage vagy Áram).

```bash
curl -s 'http://127.0.0.1:8080/json.htm?type=command&param=getdevices&rid=376' | python3 -m json.tool
```

A példa megbízható helyi API-hozzáférést feltételez. Ellenőrizd a fent ismertetett JSON-mezőket.

### Kezelőfelület – Dashboard

Első létrehozásukkor az alábbi eszközök automatikusan kedvencek lesznek:

| Unit | Eszköz |
|---:|---|
| 6* | Napelemes termelés |
| 23 | Inverter állapota |
| 25 | Napi termelés |
| 26 | Havi termelés |
| 27 | Éves termelés |
| 62 | Saját felhasználás aránya |
| 63 | Önellátottság aránya |

*Új telepítéskor előnyben részesített korábbi Unit-szám; meglévő telepítésnél eltérhet. A meglévő kedvenceket a plugin nem írja felül. A vételezett és visszatáplált teljesítmény manuálisan hozzáadható a dashboardhoz. Mérő nélkül az arányszámok nem szolgáltatnak értelmezhető adatot.

### Elérhető eszközök

| Unit | Eszköz | Mértékegység |
|---:|---|---|
| 1 | MPPT 1 áramerősség | A |
| 2 | AC áramerősség | A |
| 3 | Hálózati frekvencia | Hz |
| 4 | AC feszültség | V |
| 5 | MPPT 1 feszültség | V |
| 6 | Napelemes termelés | W / kWh |
| 20 | Inverter típusa | Szöveg |
| 21 | Inverter sorozatszáma | Szöveg |
| 22 | Inverter névleges teljesítménye | W |
| 23 | Inverter állapota | Riasztás |
| 24 | Inverter hibakódja | Szöveg |
| 25 | Napi termelés | kWh |
| 26 | Havi termelés | kWh |
| 27 | Éves termelés | kWh |
| 28 | Látszólagos teljesítmény | VA |
| 30 | Teljesítménytényező | cos φ |
| 31 | Feszültség L1 | V |
| 32 | Feszültség L2 | V |
| 33 | Feszültség L3 | V |
| 34 | Áramerősség L1 | A |
| 35 | Áramerősség L2 | A |
| 36 | Áramerősség L3 | A |
| 37 | MPPT 1 teljesítmény | W |
| 38 | MPPT 2 feszültség | V |
| 39 | MPPT 2 áramerősség | A |
| 40 | MPPT 2 teljesítmény | W |
| 41 | MPPT 3 feszültség | V |
| 42 | MPPT 3 áramerősség | A |
| 43 | MPPT 3 teljesítmény | W |
| 44 | MPPT 4 feszültség | V |
| 45 | MPPT 4 áramerősség | A |
| 46 | MPPT 4 teljesítmény | W |
| 50 | Datamanager típusa | Szöveg |
| 51 | Datamanager hardververziója | Szöveg |
| 52 | Datamanager firmware-verziója | Szöveg |
| 53 | Datamanager azonosítója | Szöveg |
| 54 | API-verzió | Szöveg |
| 55 | Inverter hatásfoka | % |
| 60 | Vételezett teljesítmény | W |
| 61 | Visszatáplált teljesítmény | W |
| 62 | Saját felhasználás aránya | % |
| 63 | Önellátottság aránya | % |

Az 1–6. Unit az előnyben részesített korábbi pozíció; a plugin a meglévő DeviceID-ket keresi meg először, majd szükség esetén az 1–19. tartomány szabad helyeit használja. A 20–63. Unit a bővített eszközök tartománya, kihagyásokkal a későbbi funkciók számára. A 60–63. Unit a hálózati mérésektől függ. Egyes eszközök nulla vagy `-` értéket mutathatnak, ha az opcionális API-mezők hiányoznak.

### Termelési statisztikák és adatmegőrzés

A 25–27. Unit a napi, aktuális naptári havi és aktuális naptári éves termelést mutatja. A napi érték a termelési eszköz `CounterToday` mezőjéből származik. A havi és éves érték a Domoticz számlálógrafikonjának korábbi napi adataiból (`range=year`, `v` mező), valamint a mai termelésből készül. A hiányzó napokat a plugin nem rekonstruálja és nem becsüli meg; hiányos előzmények esetén az összesítés is hiányos. Az élettartam-termelés nem azonos az éves termeléssel.

A plugin elsődlegesen az `F_PAC`, ennek hiányában az `FV_POWER` termelési eszközt használja. Az aktuális termelés forrása a `PAC` és `TOTAL_ENERGY`, tartalék adatforrásként a PowerFlow `P` és `E_Total` mezői. A korábbi `FV_POWER` eszköz elsődlegesen a telephelyszintű értékeket használja, ha elérhetők. Hiányzó vagy negatív kumulált energiaadat esetén lehetőség szerint megmarad a korábbi számláló; a csökkenő számlálóérték frissítése elmarad. A felismert sorozatszám megváltozásakor a plugin az előzmények védelmében leállítja a frissítést.

Az új numerikus eszközök kezdőértéke nulla, a szöveges eszközöké `-`. A meglévő, nem üres értékeket a plugin induláskor nem nullázza. A hiányzó opcionális mezők nulla vagy `-` értékkel és `TimedOut=0` állapottal frissülnek; ez nem igazolja a tényleges nulla mérést. Valódi kommunikációs hiba esetén az érintett eszközök korábbi értékei megmaradhatnak időtúllépéses jelzéssel. A történeti adatok vagy a napi számláló hiánya szintén időtúllépést okozhat a termelési statisztikáknál.

### Az energetikai mutatók értelmezése

A számítások akkumulátor nélküli rendszerekre érvényesek, pillanatnyi AC termeléssel, nem kumulált energiaértékekkel:

```text
Összes napelemes termelés = Saját inverter AC termelése + További inverterek AC termelése
Fogyasztás = Összes napelemes termelés + Vételezés − Visszatáplálás
Saját felhasználás = Összes napelemes termelés − Visszatáplálás
Saját felhasználás aránya = Saját felhasználás / Összes napelemes termelés × 100
Önellátottság aránya = Saját felhasználás / Fogyasztás × 100
```

Az első arányszám megmutatja, hogy a megtermelt napelemes teljesítmény mekkora részét használjuk fel helyben. A második megmutatja, hogy a pillanatnyi fogyasztás mekkora részét fedezi a saját termelés. A fogyasztás és a helyben felhasznált teljesítmény köztes számítási érték, nem önálló eszköz. Nulla nevező esetén az arányszám nulla.

| Mérési adat | Napelemes többlet | Nem elegendő termelés |
|---|---:|---:|
| Saját inverter termelése | 3000 W | 600 W |
| További inverter termelése | 2000 W | 400 W |
| Összes termelés | 5000 W | 1000 W |
| Fogyasztás | 2000 W | 4000 W |
| Hálózati vételezés | 0 W | 3000 W |
| Hálózati visszatáplálás | 3000 W | 0 W |
| Saját felhasználás | 2000 W | 1000 W |
| Saját felhasználás aránya | 40% | 100% |
| Önellátottság aránya | 100% | 25% |

Ezek pillanatnyi üzemi mutatók, nem napi, havi vagy éves energetikai arányszámok.

#### Inverter hatásfoka

```text
MPPT teljesítmény = Feszültség × Áramerősség
DC bemeneti teljesítmény = Az elérhető MPPT teljesítmények összege (1–4)
Inverter hatásfoka = AC kimeneti teljesítmény / DC bemeneti teljesítmény × 100
```

A számításhoz érvényes MPPT-adatok, pozitív DC bemeneti teljesítmény, a számított DC teljesítményt meg nem haladó AC kimeneti teljesítmény és az akkumulátor hiányának igazolása szükséges. A feltételek hiányában az érték nulla. A teljesen hiányzó MPPT-csatornák befolyásolhatják a pontosságot. A kijelzett érték tájékoztató jellegű, nem hitelesített hatásfokmérés. Az összes DC teljesítmény nem jelenik meg külön eszközként.

### Inverterállapot és hibakód figyelése

A 23. Unit Domoticz Alert típusú eszköz, amely az inverter által közölt üzemi állapotot mutatja. A 7-es állapotkód működést jelez; a 13-as kód vagy a Sleeping állapot Éjszakai készenlétként jelenhet meg. Kommunikációs hiba esetén Kommunikációs hiba állapot jelenik meg. A 24. Unit külön mutatja az inverter hibakódját, amelynek jelentését a gyártói dokumentáció alapján kell értelmezni. A nem nulla hibakód ebben a verzióban nem vált ki automatikusan kritikus riasztást.

Az éjszakai készenlét az API állapotadatán alapul, nem a napkelte és napnyugta számításán. Ha az inverter éjszaka elérhetetlenné válik, a plugin nem feltételez nulla termelést. Érvényes külső P1-adatok esetén a hálózati értékek frissítése folytatódhat, de az arányszámokhoz érvényes invertertermelés szükséges. Automatizálás előtt ellenőrizd az adatfrissítési időpontot és az időtúllépéses állapotot.

### Integráció az okos otthon automatizálási rendszerével

A szabványos Domoticz eszközök felhasználhatók napelemes többlet alapján történő hőszivattyú-vezérléshez, használati melegvíz készítéséhez, elektromos gépjármű töltéséhez és időben rugalmas fogyasztók ütemezéséhez. A plugin monitorozási adatokat biztosít; a berendezések vezérléséhez megfelelő automatizálási szabályok vagy külön vezérlőpluginok szükségesek. Csak ellenőrzött, friss mérési adatokat használj megfelelő védelmi feltételekkel.

### Támogatott nyelvek

A fordítási fájlok elnevezése `fronius_translate_<nyelvkód>.json`. A plugin automatikusan a Domoticzban beállított nyelvet választja, hiányzó vagy olvashatatlan nyelvi fájl esetén angolra vált, hiányzó fordítási kulcs esetén pedig az eredeti szöveget használja. A meglévő eszközök neve nem változik automatikusan. Az elérhető nyelvek köre a repositoryban mellékelt fájloktól függ.

### Frissítés és átállás az eredeti Fronius HTTP pluginról

Meglévő Git-alapú telepítés esetén lépj be a tényleges plugin-könyvtárba, majd futtasd:

```bash
git pull
```

Indítsd újra a Domoticzot. A fent ismertetett alapértelmezett telepítés könyvtára a Szélessáv firmware esetén `/lib/domoticz/plugins/Domoticz-Fronius`.

A plugin megtartja az eredeti `FroniusHttp` hardverkulcsot, és felismeri a korábbi `F_IDC`, `F_IAC`, `F_FAC`, `F_UAC`, `F_UDC`, `F_PAC` és `FV_POWER` DeviceID-ket. Az IDX-azonosítók és mérési előzmények megőrzése érdekében ne töröld a meglévő hardvert vagy annak eszközeit.

1. Készíts biztonsági mentést a Domoticz adatbázisáról és a meglévő plugin könyvtáráról.
2. Állítsd le a Domoticzot, és a meglévő könyvtárban cseréld le a régi pluginfájlokat az újakra, a nyelvi fájlokkal együtt. Ne telepíts két azonos hardverkulcsú plugint.
3. Indítsd újra a Domoticzot, és ellenőrizd a meglévő hardverbeállításokat, különösen a Mode1–Mode6 mezőket (invertercím, port, külső IDX-lista, protokoll, frissítési időköz és naplózás).
4. Ellenőrizd az eredeti termelési eszköz IDX-azonosítóját, kumulált számlálóját és történeti grafikonjait, mielőtt az új statisztikákat használod.

A bővített eszközök a kijelölt szabad Unit-pozíciókban jönnek létre, 20-tól kezdődően. Az ezeken a helyeken található, nem kompatibilis DeviceID-jű eszközöket a normál frissítés nem írja felül. Az átállás kompatibilis korábbi telepítésekhez készült; a biztonsági mentés törlése előtt ellenőrizd az eredményt. Eltérő sorozatszámú vagy alacsonyabb számlálóértékű fizikai csereinverterhez külön migrációs eljárás szükséges.

### Hibakeresés

**Az inverter nem található:** ellenőrizd az IP-címet, portot, protokollt, a Solar API engedélyezését és a GetInverterInfo választ. A végpontnak pontosan egy invertert kell visszaadnia. Szükség esetén ismételd meg a tesztet termelési időszakban.

**A termelés elérhető, de az arányszámok hiányoznak vagy nullák:** ellenőrizd a P1 IDX-listát, a szükséges JSON-mezőket, LastUpdate időbélyegeket, a saját P_Grid adatot és az akkumulátor felismerését. A mérési határon belüli minden inverter pontosan egyszer szerepeljen.

**A havi vagy éves termelés túl alacsony:** ellenőrizd az eredeti termelési eszköz CounterToday értékét és napi számlálógrafikonját. A hiányos Domoticz-előzményeket a plugin nem tudja rekonstruálni.

**Leállt a frissítés vagy nem növekszik a számláló:** ellenőrizd a naplóban a megváltozott sorozatszámot, csökkenő energiaszámlálót, érvénytelen DeviceID-t és API-hibákat. Ne nullázd a számlálót pusztán a figyelmeztetések megszüntetése érdekében.

Szükség esetén kapcsold be a Verbose vagy Debug naplózást. Az API-kérések időtúllépési határa kérésenként öt másodperc; hiba után korábbi értékek maradhatnak láthatók.

### Hibabejelentések

Kérjük megadni az inverter típusát, firmware/Datamanager verzióját, a mérő típusát és kiválasztott adatforrását, a plugin és a Domoticz verzióját, valamint a kapcsolódó naplóbejegyzéseket. Közzététel előtt távolítsd el a hitelesítési adatokat, sorozatszámokat és egyéb érzékeny információkat. A hibabejelentéseket és fejlesztési javaslatokat a repository Issues menüpontjában várjuk.

### A projektről

A plugin a **Szélessáv Okos Otthon** projekt részeként készül, amelynek célja a gyártófüggetlen, helyben működő, felhőszolgáltatásoktól független otthonautomatizálás megvalósítása OpenWrt és Domoticz környezetben.

- Weboldal: https://www.szelessavmuhely.hu/hu/
- GitHub: https://github.com/szelessavalapitvany

### Licenc

A vonatkozó licencfeltételeket a repository LICENSE fájlja tartalmazza. A plugin független közösségi fejlesztés, nem a Fronius hivatalos terméke vagy integrációja.
