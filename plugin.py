
"""
Fronius inverter extended Python plugin for Domoticz
Author: szelessav
Version: 0.1.0 (2026-12-15) - see history.txt for versions history
"""
"""
<plugin key="FroniusHttp" name="Fronius inverter extended" author="szelessav" version="0.1.0">
	<description>
		<h2>Fronius inverter extended</h2><br/>
		Monitoring Fronius inverters using the local Solar API without cloud services.<br/>
		Fronius inverterek monitorozása helyi Solar API használatával, felhőszolgáltatás nélkül.
		<br/><br/>
		The plugin automatically identifies the inverter and retrieves production and electrical measurement data.<br/>
		A plugin automatikusan azonosítja az invertert, és lekérdezi a termelési és villamos mérési adatokat.
		<br/><br/>
		Historical energy calculations use Domoticz data.<br/>
		Az időszakos termelés számítása a Domoticz adataiból történik.
		<br/><br/>
		Alternative P1 energy meters and additional inverters are supported.<br/>
		Alternatív P1 energiamérők és további inverterek használata támogatott.
		<br/><br/>
		Enter the P1 energy meter and/or additional inverter production device IDX values, separated by commas. The order is irrelevant.<br/>
		Add meg a P1 energiamérő és/vagy további inverterek termelési eszközeinek IDX értékeit, vesszővel elválasztva. A sorrend tetszőleges.
		<br/><br/>
		Self-consumption ratio and self-sufficiency ratio calculations are available for systems without battery storage.<br/>
		A saját felhasználás és az önellátottság arányának számítása akkumulátor nélküli rendszerekhez támogatott.
		<br/><br/>
		Battery and detailed native Smart Meter support are not implemented in this test version.<br/>
		Az akkumulátor és a saját Smart Meter részletes támogatása ebben a tesztverzióban még nem készült el.
	</description>
	<params>
		<param field="Address" label="Domoticz IP Address" width="200px" required="true" default="127.0.0.1"/>
		<param field="Port" label="Port" width="40px" required="true" default="8080"/>
		<param field="Username" label="Username" width="200px" required="false" default=""/>
		<param field="Password" label="Password" width="200px" required="false" default=""/>
		<param field="Mode1" label="Inverter IP Address" width="200px" required="true" default=""/>
		<param field="Mode2" label="Inverter port" width="60px" required="true" default="80"/>
		<param field="Mode3" label="P1 or additional inverter IDX(s), comma-separated" width="200px" required="false" default=""/>
		<param field="Mode4" label="Protocol" width="80px">
			<options>
				<option label="HTTP" value="http" default="true"/>
				<option label="HTTPS" value="https"/>
			</options>
		</param>
		<param field="Mode5" label="Update cycle minutes" width="40px" required="true" default="1"/>
		<param field="Mode6" label="Logging Level" width="200px">
			<options>
				<option label="Normal" value="Normal" default="true"/>
				<option label="Verbose" value="Verbose"/>
				<option label="Debug - Python Only" value="2"/>
				<option label="Debug - Basic" value="62"/>
				<option label="Debug - Basic+Messages" value="126"/>
				<option label="Debug - Connections Only" value="16"/>
				<option label="Debug - Connections+Queue" value="144"/>
				<option label="Debug - All" value="-1"/>
			</options>
		</param>
	</params>
</plugin>
"""

import Domoticz
import json
from urllib import parse, request
from datetime import datetime, timedelta
import os
import base64
import html
import math


class deviceparam:

	def __init__(self, unit, nvalue, svalue):
		self.unit = unit
		self.nvalue = nvalue
		self.svalue = svalue


class TranslationLoader:

	def __init__(self, language="en"):
		self.translations = self.load_translations(language)

		if not self.translations and language != "en":
			self.translations = self.load_translations("en")

	def load_translations(self, language):
		file_path = os.path.join(Parameters["HomeFolder"], f"fronius_translate_{language}.json")

		try:
			with open(file_path, "r", encoding="utf-8") as file:
				return json.load(file)

		except (OSError, ValueError) as e:
			Domoticz.Debug(f"Error loading the file '{file_path}': {e}")
			return {}

	def t(self, text):
		return self.translations.get(text, text)


class BasePlugin:

	def __init__(self):
		self.debug = False
		self.loglevel = "Normal"
		self.statussupported = True
		self.nextupdate = datetime.now()
		self.Frissitesiciklus = 1
		self.inverter_id = None
		self.inverter_serial = ""
		self.inverter_model = ""
		self.inverter_power = None
		self.inverter_data = {}
		self.meter_data = {}
		self.powerflow_data = {}
		self.logger_data = {}
		self.solar_production = None
		self.battery_data = {}
		self.storage_present = None
		self.capabilities = {"three_phase": None, "logger": None}
		self.device_units = {}
		self.production_unit = None
		self.ready = False

	def createDevices(self):

		# ------------------------------------------------------------
		# Legacy devices | Eredeti eszközök
		# Unit 1-19
		# ------------------------------------------------------------

		self.mapDevices()

		# MPPT 1 current | MPPT 1 áramerősség
		if "F_IDC" not in self.device_units:
			unit = self.getLegacyUnit(1)
			if unit is not None:
				Domoticz.Device(Name=self.tl.t("MPPT 1 current"), Unit=unit, DeviceID="F_IDC", Type=243, Subtype=23, Switchtype=0, Used=1).Create()
				self.UpdateDevice(unit, 0, "0;0")

		# AC current | AC áramerősség
		if "F_IAC" not in self.device_units:
			unit = self.getLegacyUnit(2)
			if unit is not None:
				Domoticz.Device(Name=self.tl.t("AC current"), Unit=unit, DeviceID="F_IAC", Type=243, Subtype=23, Switchtype=0, Used=1).Create()
				self.UpdateDevice(unit, 0, "0;0")

		# Network frequency | Hálózati frekvencia
		if "F_FAC" not in self.device_units:
			unit = self.getLegacyUnit(3)
			if unit is not None:
				Domoticz.Device(Name=self.tl.t("Network frequency"), Unit=unit, DeviceID="F_FAC", Type=243, Subtype=31, Switchtype=0, Options={"Custom": "1;Hz"}, Used=1).Create()
				self.UpdateDevice(unit, 0, "0;0")

		# AC voltage | AC feszültség
		if "F_UAC" not in self.device_units:
			unit = self.getLegacyUnit(4)
			if unit is not None:
				Domoticz.Device(Name=self.tl.t("AC voltage"), Unit=unit, DeviceID="F_UAC", Type=243, Subtype=8, Switchtype=0, Used=1).Create()
				self.UpdateDevice(unit, 0, "0;0")

		# MPPT 1 voltage | MPPT 1 feszültség
		if "F_UDC" not in self.device_units:
			unit = self.getLegacyUnit(5)
			if unit is not None:
				Domoticz.Device(Name=self.tl.t("MPPT 1 voltage"), Unit=unit, DeviceID="F_UDC", Type=243, Subtype=8, Switchtype=0, Used=1).Create()
				self.UpdateDevice(unit, 0, "0;0")

		# Solar production | Napelemes termelés
		if "F_PAC" not in self.device_units and "FV_POWER" not in self.device_units:
			unit = self.getLegacyUnit(6)
			if unit is not None:
				Domoticz.Device(Name=self.tl.t("Solar production"), Unit=unit, DeviceID="F_PAC", Type=243, Subtype=29, Switchtype=0, Used=1).Create()
				self.UpdateDevice(unit, 0, "0;0")
				if unit in Devices:
					self.addfavorite(Devices[unit].ID)

		# ------------------------------------------------------------
		# Extended inverter devices | Bővített invertereszközök
		# Unit 20-49
		# ------------------------------------------------------------

		# Inverter model | Inverter típusa
		if 20 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter model"), Unit=20, DeviceID="20", Type=243, Subtype=19, Used=1).Create()
			self.UpdateDevice(20, 0, "-")

		# Inverter serial number | Inverter sorozatszáma
		if 21 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter serial number"), Unit=21, DeviceID="21", Type=243, Subtype=19, Used=1).Create()
			self.UpdateDevice(21, 0, "-")

		# Inverter rated power | Inverter névleges teljesítménye
		if 22 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter rated power"), Unit=22, DeviceID="22", Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			self.UpdateDevice(22, 0, "0")

		# Inverter status | Inverter állapota
		if 23 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter status"), Unit=23, DeviceID="23", Type=243, Subtype=22, Used=1).Create()
			self.UpdateDevice(23, 0, "-")
			if 23 in Devices:
				self.addfavorite(Devices[23].ID)

		# Inverter error code | Inverter hibakódja
		if 24 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter error code"), Unit=24, DeviceID="24", Type=243, Subtype=19, Used=1).Create()
			self.UpdateDevice(24, 0, "0")

		# Daily solar production | Napi termelés
		if 25 not in Devices:
			Domoticz.Device(Name=self.tl.t("Daily solar production"), Unit=25, DeviceID="25", Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			self.UpdateDevice(25, 0, "0")
			if 25 in Devices:
				self.addfavorite(Devices[25].ID)

		# Monthly solar production | Havi termelés
		if 26 not in Devices:
			Domoticz.Device(Name=self.tl.t("Monthly solar production"), Unit=26, DeviceID="26", Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			self.UpdateDevice(26, 0, "0")
			if 26 in Devices:
				self.addfavorite(Devices[26].ID)

		# Yearly solar production | Éves termelés
		if 27 not in Devices:
			Domoticz.Device(Name=self.tl.t("Yearly solar production"), Unit=27, DeviceID="27", Type=243, Subtype=31, Options={"Custom": "1;kWh"}, Used=1).Create()
			self.UpdateDevice(27, 0, "0")
			if 27 in Devices:
				self.addfavorite(Devices[27].ID)

		# Apparent power | Látszólagos teljesítmény
		if 28 not in Devices:
			Domoticz.Device(Name=self.tl.t("Apparent power"), Unit=28, DeviceID="28", Type=243, Subtype=31, Options={"Custom": "1;VA"}, Used=1).Create()
			self.UpdateDevice(28, 0, "0")

		# 29 - Reserved: Reactive power | Meddő teljesítmény

		# Power factor | Teljesítménytényező
		if 30 not in Devices:
			Domoticz.Device(Name=self.tl.t("Power factor"), Unit=30, DeviceID="30", Type=243, Subtype=31, Options={"Custom": "1;cos φ"}, Used=1).Create()
			self.UpdateDevice(30, 0, "0")

		# Voltage L1 | Feszültség L1
		if 31 not in Devices:
			Domoticz.Device(Name=self.tl.t("Voltage L1"), Unit=31, DeviceID="31", Type=243, Subtype=8, Used=1).Create()
			self.UpdateDevice(31, 0, "0")

		# Voltage L2 | Feszültség L2
		if 32 not in Devices:
			Domoticz.Device(Name=self.tl.t("Voltage L2"), Unit=32, DeviceID="32", Type=243, Subtype=8, Used=1).Create()
			self.UpdateDevice(32, 0, "0")

		# Voltage L3 | Feszültség L3
		if 33 not in Devices:
			Domoticz.Device(Name=self.tl.t("Voltage L3"), Unit=33, DeviceID="33", Type=243, Subtype=8, Used=1).Create()
			self.UpdateDevice(33, 0, "0")

		# Current L1 | Áramerősség L1
		if 34 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current L1"), Unit=34, DeviceID="34", Type=243, Subtype=23, Used=1).Create()
			self.UpdateDevice(34, 0, "0")

		# Current L2 | Áramerősség L2
		if 35 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current L2"), Unit=35, DeviceID="35", Type=243, Subtype=23, Used=1).Create()
			self.UpdateDevice(35, 0, "0")

		# Current L3 | Áramerősség L3
		if 36 not in Devices:
			Domoticz.Device(Name=self.tl.t("Current L3"), Unit=36, DeviceID="36", Type=243, Subtype=23, Used=1).Create()
			self.UpdateDevice(36, 0, "0")

		# MPPT 1 power | MPPT 1 teljesítmény
		if 37 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 1 power"), Unit=37, DeviceID="37", Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			self.UpdateDevice(37, 0, "0")

		# MPPT 2 voltage | MPPT 2 feszültség
		if 38 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 2 voltage"), Unit=38, DeviceID="38", Type=243, Subtype=8, Used=1).Create()
			self.UpdateDevice(38, 0, "0")

		# MPPT 2 current | MPPT 2 áramerősség
		if 39 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 2 current"), Unit=39, DeviceID="39", Type=243, Subtype=23, Used=1).Create()
			self.UpdateDevice(39, 0, "0")

		# MPPT 2 power | MPPT 2 teljesítmény
		if 40 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 2 power"), Unit=40, DeviceID="40", Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			self.UpdateDevice(40, 0, "0")

		# MPPT 3 voltage | MPPT 3 feszültség
		if 41 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 3 voltage"), Unit=41, DeviceID="41", Type=243, Subtype=8, Used=1).Create()
			self.UpdateDevice(41, 0, "0")

		# MPPT 3 current | MPPT 3 áramerősség
		if 42 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 3 current"), Unit=42, DeviceID="42", Type=243, Subtype=23, Used=1).Create()
			self.UpdateDevice(42, 0, "0")

		# MPPT 3 power | MPPT 3 teljesítmény
		if 43 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 3 power"), Unit=43, DeviceID="43", Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			self.UpdateDevice(43, 0, "0")

		# MPPT 4 voltage | MPPT 4 feszültség
		if 44 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 4 voltage"), Unit=44, DeviceID="44", Type=243, Subtype=8, Used=1).Create()
			self.UpdateDevice(44, 0, "0")

		# MPPT 4 current | MPPT 4 áramerősség
		if 45 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 4 current"), Unit=45, DeviceID="45", Type=243, Subtype=23, Used=1).Create()
			self.UpdateDevice(45, 0, "0")

		# MPPT 4 power | MPPT 4 teljesítmény
		if 46 not in Devices:
			Domoticz.Device(Name=self.tl.t("MPPT 4 power"), Unit=46, DeviceID="46", Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			self.UpdateDevice(46, 0, "0")

		# 47 - Reserved: Inverter temperature | Inverter hőmérséklete
		# 48 - Reserved: Inverter operating hours | Inverter üzemórái
		# 49 - Reserved

		# ------------------------------------------------------------
		# System information | Rendszerinformációk
		# Unit 50-59
		# ------------------------------------------------------------

		# Datamanager type | Datamanager típusa
		if 50 not in Devices:
			Domoticz.Device(Name=self.tl.t("Datamanager type"), Unit=50, DeviceID="50", Type=243, Subtype=19, Used=1).Create()
			self.UpdateDevice(50, 0, "-")

		# Datamanager hardware version | Datamanager hardververziója
		if 51 not in Devices:
			Domoticz.Device(Name=self.tl.t("Datamanager hardware version"), Unit=51, DeviceID="51", Type=243, Subtype=19, Used=1).Create()
			self.UpdateDevice(51, 0, "-")

		# Datamanager firmware version | Datamanager firmware-verziója
		if 52 not in Devices:
			Domoticz.Device(Name=self.tl.t("Datamanager firmware version"), Unit=52, DeviceID="52", Type=243, Subtype=19, Used=1).Create()
			self.UpdateDevice(52, 0, "-")

		# Datamanager ID | Datamanager azonosítója
		if 53 not in Devices:
			Domoticz.Device(Name=self.tl.t("Datamanager ID"), Unit=53, DeviceID="53", Type=243, Subtype=19, Used=1).Create()
			self.UpdateDevice(53, 0, "-")

		# API version | API-verzió
		if 54 not in Devices:
			Domoticz.Device(Name=self.tl.t("API version"), Unit=54, DeviceID="54", Type=243, Subtype=19, Used=1).Create()
			self.UpdateDevice(54, 0, "-")

		# Inverter efficiency | Inverter hatásfoka
		if 55 not in Devices:
			Domoticz.Device(Name=self.tl.t("Inverter efficiency"), Unit=55, DeviceID="55", Type=243, Subtype=31, Options={"Custom": "1;%"}, Used=1).Create()
			self.UpdateDevice(55, 0, "0")

		# ------------------------------------------------------------
		# Energy meter | Energiamérő
		# Unit 60-89
		# ------------------------------------------------------------

		# Grid import power | Vételezett teljesítmény
		if 60 not in Devices:
			Domoticz.Device(Name=self.tl.t("Grid import power"), Unit=60, DeviceID="60", Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			self.UpdateDevice(60, 0, "0")

		# Grid export power | Visszatáplált teljesítmény
		if 61 not in Devices:
			Domoticz.Device(Name=self.tl.t("Grid export power"), Unit=61, DeviceID="61", Type=243, Subtype=31, Options={"Custom": "1;W"}, Used=1).Create()
			self.UpdateDevice(61, 0, "0")

		# Self-consumption ratio | Saját felhasználás aránya
		if 62 not in Devices:
			Domoticz.Device(Name=self.tl.t("Self-consumption ratio"), Unit=62, DeviceID="62", Type=243, Subtype=6, Used=1).Create()
			self.UpdateDevice(62, 0, "0")
			if 62 in Devices:
				self.addfavorite(Devices[62].ID)

		# Self-sufficiency ratio | Önellátottság aránya
		if 63 not in Devices:
			Domoticz.Device(Name=self.tl.t("Self-sufficiency ratio"), Unit=63, DeviceID="63", Type=243, Subtype=6, Used=1).Create()
			self.UpdateDevice(63, 0, "0")
			if 63 in Devices:
				self.addfavorite(Devices[63].ID)

		# ------------------------------------------------------------
		# Unit 90-119 reserved for additional calculated values
		# További számított értékek számára fenntartva
		# ------------------------------------------------------------

		# ------------------------------------------------------------
		# Unit 120-149 reserved for battery support
		# Akkumulátortámogatás számára fenntartva
		# ------------------------------------------------------------

		self.mapDevices()

		# Initialize empty extended devices | Üres bővített eszközök inicializálása
		for unit in (20, 21, 22, 23, 24, 25, 26, 27, 28, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 50, 51, 52, 53, 54, 55, 60, 61, 62, 63):
			if unit in Devices and not str(Devices[unit].sValue).strip():
				self.UpdateDevice(unit, 0, "-" if unit in (20, 21, 23, 50, 51, 52, 53, 54) else "0")

	def onStart(self):
		self.tl = TranslationLoader(Parameters.get("Language", "en"))

		# Logging level | Naplózási szint
		try:
			debuglevel = int(Parameters["Mode6"])
		except (ValueError, TypeError):
			debuglevel = 0

		self.debug = debuglevel != 0
		Domoticz.Debugging(debuglevel)
		self.loglevel = "Verbose" if self.debug else Parameters.get("Mode6", "Normal")

		if self.debug:
			DumpConfigToLog()

		# Status logging support | Status naplózás támogatása
		try:
			Domoticz.Status("Fronius inverter extended plugin started")
		except Exception:
			self.statussupported = False

		# Create all devices | Összes eszköz létrehozása
		self.createDevices()

		# Update interval | Frissítési ciklus
		try:
			self.Frissitesiciklus = max(1, int(Parameters["Mode5"]))
		except (ValueError, TypeError):
			self.Frissitesiciklus = 1
			Domoticz.Error("Invalid update interval, using 1 minute | Érvénytelen frissítési időköz, alapértelmezett 1 perc")

		# Inverter configuration | Inverter konfiguráció
		if not Parameters["Mode1"].strip() or Parameters["Mode1"].strip() in ("80", "443"):
			Domoticz.Error("Invalid inverter IP address | Érvénytelen inverter IP-cím")
			return

		try:
			if not 1 <= int(Parameters["Mode2"]) <= 65535:
				raise ValueError()
		except (ValueError, TypeError):
			Domoticz.Error("Invalid inverter port | Érvénytelen inverterport")
			return

		# External devices | Külső eszközök
		if Parameters["Mode3"].strip():
			idxlist = Parameters["Mode3"].split(",")
			if not all(idx.strip().isdigit() and int(idx.strip()) > 0 for idx in idxlist):
				Domoticz.Error("Invalid external device configuration | Érvénytelen külső eszköz konfiguráció")
				return

		self.ready = True
		self.findInverter()

	def onStop(self):
		self.ready = False
		Domoticz.Debugging(0)

	def onHeartbeat(self):
		if not self.ready:
			return

		self.now = datetime.now()

		if self.nextupdate > self.now:
			return

		self.nextupdate = self.now + timedelta(minutes=self.Frissitesiciklus)
		self.inverter_data = {}
		self.powerflow_data = {}
		self.meter_data = {}
		self.solar_production = None

		self.mapDevices()

		if not self.inverter_id:
			self.findInverter()

		if not self.ready:
			return

		if self.inverter_id:
			self.readInverter()

		if not self.inverter_data:
			self.inverterUnavailable()
		else:
			self.updateSystemInformation()

		# Historical data from Domoticz | Korábbi adatok a Domoticzból
		self.calculateEnergy()

		# Energy meter | Energiamérő
		self.readMeter()

	def mapDevices(self):
		self.device_units = {}

		for unit in Devices:
			deviceid = str(Devices[unit].DeviceID)
			if deviceid not in self.device_units:
				self.device_units[deviceid] = unit

		self.production_unit = self.device_units.get("F_PAC", self.device_units.get("FV_POWER"))

	def getLegacyUnit(self, preferred):
		if preferred not in Devices:
			return preferred

		for unit in range(1, 20):
			if unit not in Devices:
				return unit

		Domoticz.Error("No free legacy Unit available | Nincs szabad Unit az 1-19 tartományban")
		return None

	def findInverter(self):
		data = FroniusAPI("GetInverterInfo.cgi")

		if not data:
			return False

		inverters = bodyData(data)

		if not isinstance(inverters, dict) or not inverters:
			return False

		if len(inverters) != 1:
			Domoticz.Error("Multiple inverters on one API are not supported | Egy API mögötti több inverter még nem támogatott")
			return False

		self.inverter_id, inverter = next(iter(inverters.items()))
		self.inverter_serial = str(inverter.get("UniqueID") or "")
		self.inverter_model = html.unescape(str(inverter.get("CustomName") or ""))
		self.inverter_power = number(inverter.get("PVPower"))

		# Protect existing energy history | Meglévő energiatörténet védelme
		if 21 in Devices:
			old_serial = str(Devices[21].sValue).strip()

			if old_serial not in ("", "-", "0") and self.inverter_serial and old_serial != self.inverter_serial:
				Domoticz.Error("Inverter serial changed; updates stopped | Az inverter azonosítója megváltozott; frissítés leállítva")
				self.ready = False
				self.inverter_id = None
				return False

		Domoticz.Log("Inverter detected | Felismert inverter: " + self.inverter_model)
		Domoticz.Log("Serial number | Sorozatszám: " + self.inverter_serial)

		if self.inverter_power is not None:
			Domoticz.Log("Rated power | Névleges teljesítmény: " + str(self.inverter_power) + " W")

		# Active devices | Aktív eszközök
		active = bodyData(FroniusAPI("GetActiveDeviceInfo.cgi?DeviceClass=System")) or {}
		self.storage_present = bool(active["Storage"]) if "Storage" in active else None

		if active.get("Storage"):
			Domoticz.Log("Battery detected; support deferred | Akkumulátor észlelve; támogatása később")

		if active.get("Meter"):
			Domoticz.Log("Native meter detected | Saját mérő észlelve")

		# API version | API-verzió
		version = FroniusAPI("GetAPIVersion.cgi", root=True)

		if version:
			self.UpdateDevice(54, 0, version.get("APIVersion"))

		self.readLogger()
		self.updateSystemInformation()

		return True

	def readLogger(self):
		if self.capabilities["logger"] is False:
			return

		data = FroniusAPI("GetLoggerInfo.cgi")

		if not data:
			return

		if unsupported(data):
			self.capabilities["logger"] = False
			return

		if apiCode(data) != 0:
			return

		self.logger_data = data.get("Body", {}).get("LoggerInfo", {})

		if self.logger_data:
			self.capabilities["logger"] = True

	def updateSystemInformation(self):
		# Inverter information | Inverter információk
		self.UpdateDevice(20, 0, self.inverter_model or "-")

		if self.inverter_serial:
			self.UpdateDevice(21, 0, self.inverter_serial)
		elif 21 in Devices:
			self.UpdateDevice(21, 0, Devices[21].sValue or "-")

		self.UpdateDevice(22, 0, self.inverter_power)

		# Datamanager information | Datamanager információk
		self.UpdateDevice(50, 0, self.logger_data.get("ProductID"))
		self.UpdateDevice(51, 0, self.logger_data.get("HWVersion"))
		self.UpdateDevice(52, 0, self.logger_data.get("SWVersion"))
		self.UpdateDevice(53, 0, self.logger_data.get("UniqueID"))

		# API version | API-verzió
		if 54 in Devices:
			self.UpdateDevice(54, 0, Devices[54].sValue or "-")

	def inverterUnavailable(self):
		self.UpdateDevice(23, 4, self.tl.t("Communication error"))
		Domoticz.Error("Unable to read inverter data | Az inverter adatai nem olvashatók")

		# Actual communication failure | Tényleges kommunikációs hiba
		for deviceid in ("F_IDC", "F_IAC", "F_FAC", "F_UAC", "F_UDC", "F_PAC", "FV_POWER"):
			if deviceid in self.device_units:
				self.markTimedOut(self.device_units[deviceid])

		for unit in (24, 28, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 46, 55):
			self.markTimedOut(unit)

	def readInverter(self):
		self.inverter_data = {}
		base = "GetInverterRealtimeData.cgi?Scope=Device&DeviceId=" + parse.quote(str(self.inverter_id), safe="") + "&DataCollection="
		data = bodyData(FroniusAPI(base + "CommonInverterData")) or {}
		self.powerflow_data = bodyData(FroniusAPI("GetPowerFlowRealtimeData.fcgi")) or {}
		flow = self.powerflow_data.get("Inverters", {}).get(str(self.inverter_id), {})

		if not data and not flow:
			return

		self.inverter_data = data or {"PowerFlow": flow}
		self.WriteLog("Inverter data | Inverter adatok: " + json.dumps(data), "Verbose")
		self.WriteLog("Power flow data | Energiaáramlási adatok: " + json.dumps(self.powerflow_data), "Verbose")

		try:
			# Solar production | Napelemes termelés
			pac = measurement(data, "PAC")
			energy = measurement(data, "TOTAL_ENERGY")

			if pac is None:
				pac = number(flow.get("P"))

			if energy is None:
				energy = number(flow.get("E_Total"))

			ac = pac
			self.solar_production = ac

			# Legacy electrical measurements | Régi villamos mérési adatok
			idc = measurement(data, "IDC")
			iac = measurement(data, "IAC")
			fac = measurement(data, "FAC")
			uac = measurement(data, "UAC")
			udc = measurement(data, "UDC")

			self.updateLegacyDevice("F_IDC", idc)
			self.updateLegacyDevice("F_IAC", iac)
			self.updateLegacyDevice("F_FAC", fac)
			self.updateLegacyDevice("F_UAC", uac)
			self.updateLegacyDevice("F_UDC", udc)

			# AC solar production | AC napelemes termelés
			if "F_PAC" in self.device_units:
				self.updateProduction(self.device_units["F_PAC"], pac, energy)

			# Legacy FV_POWER | Régi FV_POWER
			if "FV_POWER" in self.device_units:
				site = self.powerflow_data.get("Site", {})
				fvpower = number(site.get("P_PV"))
				fvenergy = number(site.get("E_Total"))
				self.updateProduction(self.device_units["FV_POWER"], fvpower if fvpower is not None else pac, fvenergy if fvenergy is not None else energy)

			# Inverter status | Inverter állapota
			status = data.get("DeviceStatus", {})

			if status:
				code = status.get("StatusCode")
				state = status.get("InverterState") or {7: "Running", 13: "Night standby"}.get(code)
				if state == "Sleeping":
					state = "Night standby"

				if state is None and code is not None:
					state = "Status code: " + str(code)

				if state is not None:
					self.UpdateDevice(23, 1 if code == 7 else 0, self.tl.t(state))

				if status.get("ErrorCode") is not None:
					self.UpdateDevice(24, 0, status["ErrorCode"])
			else:
				if 23 in Devices:
					self.UpdateDevice(23, Devices[23].nValue, Devices[23].sValue or "-")

				if 24 in Devices:
					self.UpdateDevice(24, 0, Devices[24].sValue or "0")

			# Apparent power | Látszólagos teljesítmény
			sac = measurement(data, "SAC")
			self.UpdateDevice(28, 0, sac)

			# Power factor | Teljesítménytényező
			if sac is not None and sac > 0 and ac is not None and abs(ac) <= sac * 1.02:
				self.UpdateDevice(30, 0, round(min(1, abs(ac) / sac), 4))
			else:
				self.UpdateDevice(30, 0, "0")

			# MPPT 1
			ppv1 = round(udc * idc, 2) if udc is not None and idc is not None else None
			self.UpdateDevice(37, 0, ppv1)

			# MPPT 2
			udc2 = measurement(data, "UDC_2")
			idc2 = measurement(data, "IDC_2")
			ppv2 = round(udc2 * idc2, 2) if udc2 is not None and idc2 is not None else None

			self.UpdateDevice(38, 0, udc2)
			self.UpdateDevice(39, 0, idc2)
			self.UpdateDevice(40, 0, ppv2)

			# MPPT 3
			udc3 = measurement(data, "UDC_3")
			idc3 = measurement(data, "IDC_3")
			ppv3 = round(udc3 * idc3, 2) if udc3 is not None and idc3 is not None else None

			self.UpdateDevice(41, 0, udc3)
			self.UpdateDevice(42, 0, idc3)
			self.UpdateDevice(43, 0, ppv3)

			# MPPT 4
			udc4 = measurement(data, "UDC_4")
			idc4 = measurement(data, "IDC_4")
			ppv4 = round(udc4 * idc4, 2) if udc4 is not None and idc4 is not None else None

			self.UpdateDevice(44, 0, udc4)
			self.UpdateDevice(45, 0, idc4)
			self.UpdateDevice(46, 0, ppv4)

			# Inverter efficiency | Inverter hatásfoka
			complete = ppv1 is not None

			if ppv2 is None and (udc2 is not None or idc2 is not None):
				complete = False

			if ppv3 is None and (udc3 is not None or idc3 is not None):
				complete = False

			if ppv4 is None and (udc4 is not None or idc4 is not None):
				complete = False

			battery_power = number(self.powerflow_data.get("Site", {}).get("P_Akku"))
			efficiency = 0

			if complete and self.storage_present is False and battery_power in (None, 0):
				ppvtotal = sum(value for value in (ppv1, ppv2, ppv3, ppv4) if value is not None)

				if ppvtotal > 0 and ac is not None and 0 <= ac <= ppvtotal:
					efficiency = round(ac / ppvtotal * 100, 2)

			self.UpdateDevice(55, 0, efficiency)

			# Three phase measurements | Háromfázisú mérések
			if self.capabilities["three_phase"] is not False:
				response = FroniusAPI(base + "3PInverterData")

				if unsupported(response):
					self.capabilities["three_phase"] = False
				else:
					phase = bodyData(response)

					if phase:
						self.capabilities["three_phase"] = True
						self.UpdateDevice(31, 0, measurement(phase, "UAC_L1"))
						self.UpdateDevice(32, 0, measurement(phase, "UAC_L2"))
						self.UpdateDevice(33, 0, measurement(phase, "UAC_L3"))
						self.UpdateDevice(34, 0, measurement(phase, "IAC_L1"))
						self.UpdateDevice(35, 0, measurement(phase, "IAC_L2"))
						self.UpdateDevice(36, 0, measurement(phase, "IAC_L3"))

					elif phase == {} and self.capabilities["three_phase"] is not True:
						self.UpdateDevice(31, 0, uac)
						self.UpdateDevice(32, 0, "0")
						self.UpdateDevice(33, 0, "0")
						self.UpdateDevice(34, 0, iac)
						self.UpdateDevice(35, 0, "0")
						self.UpdateDevice(36, 0, "0")

					else:
						for unit in (31, 32, 33, 34, 35, 36):
							self.markTimedOut(unit)

			# Single phase measurements | Egyfázisú mérések
			if self.capabilities["three_phase"] is False:
				self.UpdateDevice(31, 0, uac)
				self.UpdateDevice(32, 0, "0")
				self.UpdateDevice(33, 0, "0")
				self.UpdateDevice(34, 0, iac)
				self.UpdateDevice(35, 0, "0")
				self.UpdateDevice(36, 0, "0")

		except (KeyError, ValueError, TypeError, IndexError) as e:
			Domoticz.Error("Invalid inverter data | Érvénytelen inverter adatok: {}".format(e))

	def updateProduction(self, unit, power, energy):
		if unit not in Devices:
			return

		# Preserve energy counter | Energiaszámláló megőrzése
		old = number(str(Devices[unit].sValue).split(";")[-1])

		if power is None:
			self.markTimedOut(unit)
			return

		if energy is None or energy < 0:
			if old is None:
				self.markTimedOut(unit)
				return

			energy = old

		if old is not None and energy + 0.01 < old:
			Domoticz.Error("Energy counter decreased; update skipped | Csökkent energiaszámláló; frissítés kihagyva")
			return

		self.UpdateDevice(unit, 0, "{};{}".format(round(power, 3), round(energy, 3)))

	def updateLegacyDevice(self, deviceid, value):
		if deviceid not in self.device_units:
			return

		if value is None:
			value = 0

		self.UpdateDevice(self.device_units[deviceid], 0, str(round(value, 4)) + ";0")

	def calculateEnergy(self):
		# Domoticz history only | Kizárólag Domoticz előzmények
		if self.production_unit is None or self.production_unit not in Devices:
			return

		idx = Devices[self.production_unit].ID
		response = DomoticzAPI("type=command&param=getdevices&rid=" + str(idx))

		if not response or not response.get("result"):
			self.markTimedOut(25)
			self.markTimedOut(26)
			self.markTimedOut(27)
			return

		device = response["result"][0]
		today = datetime.now().date()
		daily = energyKwh(device.get("CounterToday"))

		if daily is None or daily < 0:
			self.markTimedOut(25)
			self.markTimedOut(26)
			self.markTimedOut(27)
			return

		# Daily solar production | Napi termelés
		self.UpdateDevice(25, 0, round(daily, 3))

		# Historical data | Korábbi termelési adatok
		response = DomoticzAPI("type=command&param=graph&sensor=counter&idx=" + str(idx) + "&range=year")

		if not response:
			self.markTimedOut(26)
			self.markTimedOut(27)
			return

		rows = response.get("result", [])

		if not isinstance(rows, list):
			self.markTimedOut(26)
			self.markTimedOut(27)
			return

		values = {}

		for row in rows:
			try:
				day = datetime.strptime(row["d"], "%Y-%m-%d").date()
			except (KeyError, TypeError, ValueError):
				continue

			value = number(row.get("v"))

			if day < today and value is not None:
				values[day] = value

		# Monthly solar production | Havi termelés
		month_start = today.replace(day=1)
		monthly = daily + sum(value for day, value in values.items() if month_start <= day < today)
		self.UpdateDevice(26, 0, round(monthly, 3))

		# Yearly solar production | Éves termelés
		year_start = today.replace(month=1, day=1)
		yearly = daily + sum(value for day, value in values.items() if year_start <= day < today)
		self.UpdateDevice(27, 0, round(yearly, 3))

		self.WriteLog("Daily production: {} kWh | Monthly production: {} kWh | Yearly production: {} kWh".format(round(daily, 3), round(monthly, 3), round(yearly, 3)), "Verbose")

	def readExternalDevices(self):
		meterdata = None
		additional_production = 0.0
		used_idx = set()

		# Exclude own production devices | Saját termelési eszközök kizárása
		for deviceid in ("F_PAC", "FV_POWER"):
			if deviceid in self.device_units:
				unit = self.device_units[deviceid]
				if unit in Devices:
					used_idx.add(int(Devices[unit].ID))

		for idx in Parameters["Mode3"].split(","):
			idx = idx.strip()

			if not idx.isdigit() or int(idx) <= 0:
				return None

			deviceidx = int(idx)

			if deviceidx in used_idx:
				continue

			used_idx.add(deviceidx)
			data = DomoticzAPI("type=command&param=getdevices&rid=" + str(deviceidx))

			if not data or not data.get("result"):
				Domoticz.Error("Unable to read external device | Külső eszköz nem olvasható: " + str(deviceidx))
				return None

			device = data["result"][0]

			if not self.deviceAvailable(device):
				Domoticz.Error("External device unavailable | Külső eszköz nem elérhető: " + str(deviceidx))
				return None

			# Bidirectional energy meter | Kétirányú energiamérő
			if all(key in device for key in ("Usage", "UsageDeliv", "Counter", "CounterDeliv")):
				if meterdata is not None:
					Domoticz.Error("Multiple bidirectional meters | Több kétirányú energiamérő")
					return None

				import_power = powerW(device["Usage"])
				export_power = powerW(device["UsageDeliv"])

				if import_power is None or export_power is None or min(import_power, export_power) < 0:
					return None

				meterdata = {"import_power": import_power, "export_power": export_power}
				self.WriteLog("External energy meter detected | Külső energiamérő felismerve: " + str(deviceidx), "Verbose")
				self.WriteLog("External energy meter data | Külső energiamérő adatai: " + json.dumps(meterdata), "Verbose")

			# Unidirectional production meter | Egyirányú termelési mérő
			elif "Usage" in device and "CounterToday" in device and "UsageDeliv" not in device and "CounterDeliv" not in device:
				production = powerW(device["Usage"])

				if production is None or production < 0:
					return None

				additional_production += production
				self.WriteLog("Additional inverter detected | További inverter felismerve: " + str(deviceidx), "Verbose")
				self.WriteLog("Additional inverter production | További inverter termelése: {} W".format(production), "Verbose")

			else:
				Domoticz.Error("Unsupported external device | Nem támogatott külső eszköz: " + str(deviceidx))
				return None

		return {"meter": meterdata, "production": additional_production}

	def readNativeMeter(self):
		# Native power flow data | Saját mérő energiaáramlási adatai
		site = self.powerflow_data.get("Site", {})
		grid = number(site.get("P_Grid"))

		if grid is None:
			return None

		meterdata = {"import_power": max(0, grid), "export_power": max(0, -grid)}
		self.WriteLog("Native meter data | Saját mérő adatai: " + json.dumps(meterdata), "Verbose")

		return meterdata

	def deviceAvailable(self, device):
		if str(device.get("HaveTimeout", False)).lower() in ("true", "1"):
			return False

		if str(device.get("HardwareDisabled", False)).lower() in ("true", "1"):
			return False

		lastupdate = device.get("LastUpdate")

		if not lastupdate:
			return False

		try:
			updated = datetime.strptime(lastupdate, "%Y-%m-%d %H:%M:%S")
			age = (datetime.now() - updated).total_seconds()

			if age < -60 or age > max(300, self.Frissitesiciklus * 180):
				return False

		except (TypeError, ValueError):
			return False

		return True

	def readMeter(self):
		self.meter_data = {}
		additional_production = 0.0
		data = None

		# External devices | Külső eszközök
		if Parameters["Mode3"].strip():
			external = self.readExternalDevices()

			if external is None:
				self.meterUnavailable()
				return

			data = external["meter"]
			additional_production = external["production"]

		# Native Fronius energy meter | Saját Fronius energiamérő
		if data is None:
			data = self.readNativeMeter()

		# No energy meter | Nincs energiamérő
		if data is None:
			if self.inverter_data:
				self.UpdateDevice(60, 0, "0")
				self.UpdateDevice(61, 0, "0")
				self.UpdateDevice(62, 0, "0")
				self.UpdateDevice(63, 0, "0")
			else:
				self.meterUnavailable()

			return

		self.meter_data = data

		# Grid import and export | Hálózati vételezés és betáplálás
		self.UpdateDevice(60, 0, data["import_power"])
		self.UpdateDevice(61, 0, data["export_power"])

		# Battery support reserved | Akkumulátortámogatás később
		if self.storage_present is not False:
			self.UpdateDevice(62, 0, "0")
			self.UpdateDevice(63, 0, "0")
			return

		battery_power = number(self.powerflow_data.get("Site", {}).get("P_Akku"))

		if battery_power is not None and battery_power != 0:
			self.UpdateDevice(62, 0, "0")
			self.UpdateDevice(63, 0, "0")
			return

		# Total solar production | Összes napelemes termelés
		if self.solar_production is None:
			self.ratiosUnavailable()
			return

		production = self.solar_production + additional_production

		# Energy ratios | Energiaarányok
		self.calculateSelfConsumption(production, data["import_power"], data["export_power"])

	def calculateSelfConsumption(self, production, import_power, export_power):
		if any(value is None for value in (production, import_power, export_power)):
			self.ratiosUnavailable()
			return

		if min(production, import_power, export_power) < 0:
			self.ratiosUnavailable()
			return

		if export_power > production:
			self.WriteLog("Grid export exceeds solar production | A betáplálás meghaladja a napelemes termelést", "Verbose")
			self.ratiosUnavailable()
			return

		# Home consumption | Háztartás fogyasztása
		consumption = production + import_power - export_power

		# Locally consumed solar power | Helyben felhasznált napelemes teljesítmény
		selfconsumed = production - export_power

		# Self-consumption ratio | Saját felhasználás aktuális aránya
		selfconsumption = round(selfconsumed / production * 100, 2) if production > 0 else 0
		self.UpdateDevice(62, 0, selfconsumption)

		# Self-sufficiency ratio | Önellátottság aktuális aránya
		selfsufficiency = round(selfconsumed / consumption * 100, 2) if consumption > 0 else 0
		self.UpdateDevice(63, 0, selfsufficiency)

		self.WriteLog("Solar production: {} W | Home consumption: {} W | Self-consumed: {} W".format(round(production, 2), round(consumption, 2), round(selfconsumed, 2)), "Verbose")

	def markTimedOut(self, unit):
		if unit not in Devices:
			return

		if unit >= 20 and str(Devices[unit].DeviceID) not in (str(unit), "FRONIUS_EXT_" + str(unit)):
			return

		if not Devices[unit].TimedOut:
			Devices[unit].Update(nValue=Devices[unit].nValue, sValue=Devices[unit].sValue, TimedOut=1)

	def ratiosUnavailable(self):
		self.markTimedOut(62)
		self.markTimedOut(63)

	def meterUnavailable(self):
		self.markTimedOut(60)
		self.markTimedOut(61)
		self.ratiosUnavailable()

	def UpdateDevice(self, Unit, nValue, sValue):
		if Unit not in Devices:
			return

		# Protect existing device identifiers | Meglévő eszközazonosítók védelme
		if Unit >= 20 and str(Devices[Unit].DeviceID) not in (str(Unit), "FRONIUS_EXT_" + str(Unit)):
			Domoticz.Error("Invalid DeviceID | Érvénytelen DeviceID, Unit: " + str(Unit))
			return

		# Missing optional data | Nem rendelkezésre álló opcionális adatok
		if sValue is None:
			sValue = "-" if Unit in (20, 21, 23, 50, 51, 52, 53, 54) else "0"

		Domoticz.Debug("Update Unit: {} | nValue: {} | sValue: {} ({})".format(Unit, nValue, sValue, Devices[Unit].Name))
		Devices[Unit].Update(nValue=nValue, sValue=str(sValue), TimedOut=0)

	def WriteLog(self, message, level="Normal"):
		if (self.loglevel == "Verbose" and level == "Verbose") or level == "Status":
			if self.statussupported:
				Domoticz.Status(message)
			else:
				Domoticz.Log(message)
		elif level == "Normal":
			Domoticz.Log(message)

	def addfavorite(self, deviceidx):
		if DomoticzAPI("type=command&param=makefavorite&idx={}&isfavorite=1".format(deviceidx)) is None:
			Domoticz.Error("Unable to set favorite | Nem sikerült kedvencnek jelölni, IDX: " + str(deviceidx))

	def removefavorite(self, deviceidx):
		DomoticzAPI("type=command&param=makefavorite&idx={}&isfavorite=0".format(deviceidx))


global _plugin
_plugin = BasePlugin()


def onStart():
	global _plugin
	_plugin.onStart()


def onStop():
	global _plugin
	_plugin.onStop()


def onHeartbeat():
	global _plugin
	_plugin.onHeartbeat()


# Plugin utility functions ---------------------------------------------------


def DomoticzAPI(APICall):
	url = "http://{}:{}/json.htm?{}".format(Parameters["Address"], Parameters["Port"], APICall)

	try:
		req = request.Request(url)

		if Parameters.get("Username"):
			credentials = "{}:{}".format(Parameters["Username"], Parameters.get("Password", ""))
			req.add_header("Authorization", "Basic " + base64.b64encode(credentials.encode("utf-8")).decode("ascii"))

		with request.urlopen(req, timeout=5) as response:
			data = json.loads(response.read().decode("utf-8"))

			if isinstance(data, dict) and data.get("status") == "OK":
				return data

			Domoticz.Debug("Domoticz API response | Domoticz API válasz: " + str(data))

	except Exception as e:
		Domoticz.Debug("Domoticz API error | Domoticz API hiba: " + str(e))

	return None


def FroniusAPI(APICall, root=False):
	protocol = "https" if Parameters.get("Mode4", "http").lower() == "https" else "http"
	base = "/solar_api/" if root else "/solar_api/v1/"
	url = "{}://{}:{}{}{}".format(protocol, Parameters["Mode1"], Parameters["Mode2"], base, APICall)

	try:
		with request.urlopen(request.Request(url), timeout=5) as response:
			data = json.loads(response.read().decode("utf-8"))

			if isinstance(data, dict):
				return data

	except Exception as e:
		Domoticz.Debug("Fronius API error | Fronius API hiba: " + str(e))

	return None


# Generic helper functions ---------------------------------------------------


def apiCode(data):
	return data.get("Head", {}).get("Status", {}).get("Code") if isinstance(data, dict) else None


def unsupported(data):
	return apiCode(data) == 11 and "not supported" in str(data.get("Head", {}).get("Status", {}).get("Reason", "")).lower()


def bodyData(data):
	if apiCode(data) == 0:
		body = data.get("Body", {}).get("Data")

		if isinstance(body, dict):
			return body

	return None


def number(value):
	try:
		if isinstance(value, bool):
			return None

		value = float(value)
		return value if math.isfinite(value) else None

	except (TypeError, ValueError):
		return None


def measurement(data, key):
	item = data.get(key)
	return number(item.get("Value")) if isinstance(item, dict) else None


def energyKwh(value):
	if value is None:
		return None

	parts = str(value).strip().split()

	if not parts:
		return None

	amount = number(parts[0])

	if amount is None:
		return None

	if len(parts) == 1 or parts[1].lower() == "kwh":
		return amount

	if parts[1].lower() == "wh":
		return amount / 1000

	return None


def powerW(value):
	if value is None:
		return None

	parts = str(value).strip().split()

	if not parts:
		return None

	amount = number(parts[0])

	if amount is None:
		return None

	if len(parts) == 1 or parts[1].lower() in ("w", "watt", "watts"):
		return amount

	if parts[1].lower() in ("kw", "kilowatt", "kilowatts"):
		return amount * 1000

	return None


def DumpConfigToLog():
	for key in Parameters:
		if key not in ("Password", "Username") and Parameters[key] != "":
			Domoticz.Debug("'{}':'{}'".format(key, Parameters[key]))

	for unit in Devices:
		Domoticz.Debug("Device: {} - {}".format(unit, Devices[unit]))
