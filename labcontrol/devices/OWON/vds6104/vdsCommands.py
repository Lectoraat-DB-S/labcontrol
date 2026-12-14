"""OWON VDS6000/VDS2000 SCPI command builders (programming manual v1.0.4)."""


def qstr(value: str) -> str:
    """Quote a SCPI string parameter."""
    return '"' + str(value).replace('"', '""') + '"'


def ch(n: int) -> str:
    """Return a validated OWON channel designator (CH1..CH4)."""
    n = int(n)
    if n not in (1, 2, 3, 4):
        raise ValueError("channel must be 1, 2, 3 or 4")
    return f"CH{n}"


HORIZONTAL = {
    "scale": lambda value: f":HORIzontal:SCALe {value}",
    "scale?": lambda: ":HORIzontal:SCALe?",
    "offset": lambda value: f":HORIzontal:OFFSet {value}",
    "offset?": lambda: ":HORIzontal:OFFSet?",
}

CHANNEL = {
    "bandwidth": lambda n, value: f":CH{int(n)}:BANDwidth {value}",
    "bandwidth?": lambda n: f":CH{int(n)}:BANDwidth?",
    "display": lambda n, value: f":CH{int(n)}:DISPlay {value}",
    "display?": lambda n: f":CH{int(n)}:DISPlay?",
    "coupling": lambda n, value: f":CH{int(n)}:COUPling {value}",
    "coupling?": lambda n: f":CH{int(n)}:COUPling?",
    "scale": lambda n, value: f":CH{int(n)}:SCALe {value}",
    "scale?": lambda n: f":CH{int(n)}:SCALe?",
    "offset": lambda n, value: f":CH{int(n)}:OFFSet {value}",
    "offset?": lambda n: f":CH{int(n)}:OFFSet?",
    "inverse": lambda n, value: f":CH{int(n)}:INVErse {value}",
    "inverse?": lambda n: f":CH{int(n)}:INVErse?",
}

ACQUIRE = {
    "mode": lambda value: f":ACQuire:MODE {value}",
    "mode?": lambda: ":ACQuire:MODE?",
    "depth": lambda value: f":ACQuire:DEPMEM {value}",
    "depth?": lambda: ":ACQuire:DEPMEM?",
    "precision": lambda value: f":ACQuire:PRECision {value}",
    "precision?": lambda: ":ACQuire:PRECision?",
}

TRIGGER = {
    "status?": lambda: ":TRIGger:STATUS?",
    "force": lambda: ":TRIGger:FORCe",
    "half": lambda: ":TRIGger:HALF",
    "type": lambda value: f":TRIGger:TYPE {value}",
    "type?": lambda: ":TRIGger:TYPE?",
    "mode": lambda value: f":TRIGger:SINGle:MODE {value}",
    "mode?": lambda: ":TRIGger:SINGle:MODE?",
    "sweep": lambda value: f":TRIGger:SINGle:SWEep {value}",
    "sweep?": lambda: ":TRIGger:SINGle:SWEep?",
    "holdoff": lambda value: f":TRIGger:SINGle:HOLDoff {value}",
    "holdoff?": lambda: ":TRIGger:SINGle:HOLDoff?",
    "edge_source": lambda value: f":TRIGger:SINGle:EDGE:SOURce {value}",
    "edge_source?": lambda: ":TRIGger:SINGle:EDGE:SOURce?",
    "edge_coupling": lambda value: f":TRIGger:SINGle:EDGE:COUPling {value}",
    "edge_coupling?": lambda: ":TRIGger:SINGle:EDGE:COUPling?",
    "edge_slope": lambda value: f":TRIGger:SINGle:EDGE:SLOPe {value}",
    "edge_slope?": lambda: ":TRIGger:SINGle:EDGE:SLOPe?",
    "edge_level": lambda value: f":TRIGger:SINGle:EDGE:LEVel {value}",
    "edge_level?": lambda: ":TRIGger:SINGle:EDGE:LEVel?",
    "video_source": lambda value: f":TRIGger:SINGle:VIDeo:SOURce {value}",
    "video_source?": lambda: ":TRIGger:SINGle:VIDeo:SOURce?",
    "video_standard": lambda value: f":TRIGger:SINGle:VIDeo:MODU {value}",
    "video_standard?": lambda: ":TRIGger:SINGle:VIDeo:MODU?",
    "video_sync": lambda value: f":TRIGger:SINGle:VIDeo:SYNC {value}",
    "video_sync?": lambda: ":TRIGger:SINGle:VIDeo:SYNC?",
    "video_line": lambda value: f":TRIGger:SINGle:VIDeo:LNUM {value}",
    "video_line?": lambda: ":TRIGger:SINGle:VIDeo:LNUM?",
    "slope_upper": lambda value: f":TRIGger:SINGle:SLOPe:ULevel {value}",
    "slope_upper?": lambda: ":TRIGger:SINGle:SLOPe:ULevel?",
    "slope_lower": lambda value: f":TRIGger:SINGle:SLOPe:LLevel {value}",
    "slope_lower?": lambda: ":TRIGger:SINGle:SLOPe:LLevel?",
    "slope_source": lambda value: f":TRIGger:SINGle:SLOPe:SOURce {value}",
    "slope_source?": lambda: ":TRIGger:SINGle:SLOPe:SOURce?",
    "slope_time": lambda value: f":TRIGger:SINGle:SLOPe:TIME {value}",
    "slope_time?": lambda: ":TRIGger:SINGle:SLOPe:TIME?",
    "slope_when": lambda value: f":TRIGger:SINGle:SLOPe:WHEN {value}",
    "slope_when?": lambda: ":TRIGger:SINGle:SLOPe:WHEN?",
    "pulse_source": lambda value: f":TRIGger:SINGle:PULSe:SOURce {value}",
    "pulse_source?": lambda: ":TRIGger:SINGle:PULSe:SOURce?",
    "pulse_time": lambda value: f":TRIGger:SINGle:PULSe:TIME {value}",
    "pulse_time?": lambda: ":TRIGger:SINGle:PULSe:TIME?",
    "pulse_coupling": lambda value: f":TRIGger:SINGle:PULSe:COUPling {value}",
    "pulse_coupling?": lambda: ":TRIGger:SINGle:PULSe:COUPling?",
    "pulse_when": lambda value: f":TRIGger:SINGle:PULSe:WHEN {value}",
    "pulse_when?": lambda: ":TRIGger:SINGle:PULSe:WHEN?",
}

LAN = {
    "device": lambda value: f":LAN:DEVice {value}",
    "device?": lambda: ":LAN:DEVice?",
    "protocol": lambda value: f":LAN:PROTocol {value}",
    "protocol?": lambda: ":LAN:PROTocol?",
    "ip_address": lambda value: f":LAN:IPADdress {value}",
    "ip_address?": lambda: ":LAN:IPADdress?",
    "mask": lambda value: f":LAN:MASK {value}",
    "mask?": lambda: ":LAN:MASK?",
    "gateway": lambda value: f":LAN:GATeway {value}",
    "gateway?": lambda: ":LAN:GATeway?",
    "dns": lambda value: f":LAN:DNS {value}",
    "dns?": lambda: ":LAN:DNS?",
    "mac?": lambda: ":LAN:MAC?",
    "port": lambda value: f":LAN:PORT {int(value)}",
    "port?": lambda: ":LAN:PORT?",
}

WILAN = {
    "mode": lambda value: f":WLAN:MODe {value}",
    "mode?": lambda setting=None: ":WLAN:MODe?" + (f" {setting}" if setting else ""),
    "protocol": lambda value: f":WLAN:PROTocol {value}",
    "protocol?": lambda: ":WLAN:PROTocol?",
    "ip_address": lambda value: f":WLAN:IPADdress {value}",
    "ip_address?": lambda selector=None: ":WLAN:IPADdress?" + (f" {selector}" if selector else ""),
    "ssid": lambda value: f":WLAN:SSID {qstr(value)}",
    "ssid?": lambda selector=None: ":WLAN:SSID?" + (f" {selector}" if selector else ""),
    "psk": lambda value: f":WLAN:PSK {qstr(value)}",
    "psk?": lambda selector=None: ":WLAN:PSK?" + (f" {selector}" if selector else ""),
    "mac?": lambda: ":WLAN:MAC?",
    "restart": lambda: ":WLAN:RESTart",
}

WAVEFORM = {
    "data?": lambda: ":WAVeform:DATA?",
    "begin": lambda channel: f":WAVeform:BEGin {ch(channel)}",
    "preamble?": lambda: ":WAVeform:PREamble?",
    "range": lambda offset, size: f":WAVeform:RANGe {int(offset)},{int(size)}",
    "fetch?": lambda: ":WAVeform:FETCh?",
    "end": lambda: ":WAVeform:END",
}

MEASURE = {
    "display": lambda value: f":MEASure:DISPlay {value}",
    "display?": lambda: ":MEASure:DISPlay?",
    "timer": lambda value: f":MEASure:TIMer {value}",
    "timer?": lambda: ":MEASure:TIMer?",
    "source": lambda channel: f":MEASure:SOURce {ch(channel)}",
    "source?": lambda: ":MEASure:SOURce?",
    "overflow?": lambda: ":MEASure:OVERflow?",
    "item?": lambda item: f":MEASure:{item}?",
    "between?": lambda item, cha, chb: (
        f":MEASure:{item}? {ch(cha) if str(cha).isdigit() else cha},"
        f"{ch(chb) if str(chb).isdigit() else chb}"
    ),
}

# Function-generator option: documented for VDS6102/A and VDS6102P.
FUNCTION = {
    "waveform": lambda value: f":FUNCtion {value}",
    "waveform?": lambda: ":FUNCtion?",
    "frequency": lambda value: f":FUNCtion:FREQuency {value}",
    "frequency?": lambda: ":FUNCtion:FREQuency?",
    "amplitude": lambda value: f":FUNCtion:AMPLitude {value}",
    "amplitude?": lambda: ":FUNCtion:AMPLitude?",
    "offset": lambda value: f":FUNCtion:OFFSet {value}",
    "offset?": lambda: ":FUNCtion:OFFSet?",
    "ramp_symmetry": lambda value: f":FUNCtion:RAMP:SYMMetry {value}",
    "ramp_symmetry?": lambda: ":FUNCtion:RAMP:SYMMetry?",
    "pulse_duty": lambda value: f":FUNCtion:PULSe:DTYCycle {value}",
    "pulse_duty?": lambda: ":FUNCtion:PULSe:DTYCycle?",
}

# DMM option: manual identifies VDS6102DMM as the model available at publication.
MULTIMETER = {
    "voltage_dc?": lambda scale, range_: f":MEASure:VOLTage:DC? {scale},{range_}",
    "voltage_ac?": lambda scale, range_: f":MEASure:VOLTage:AC? {scale},{range_}",
    "current_dc?": lambda scale, range_: f":MEASure:CURRent:DC? {scale},{range_}",
    "current_ac?": lambda scale, range_: f":MEASure:CURRent:AC? {scale},{range_}",
    "resistance?": lambda range_: f":MEASure:RESistance? {range_}",
    "continuity?": lambda: ":MEASure:CONTinuity?",
    "diode?": lambda: ":MEASure:DIODe?",
    "capacitance?": lambda: ":MEASure:CAPacitance?",
    "temperature?": lambda unit: f":MEASure:TEMPerature? {unit}",
}

SYSTEM = {
    "idn?": lambda: "*IDN?",
    "reset": lambda: "*RST",
    "autoset": lambda: ":AUToset",
    "autoset_progress?": lambda: ":AUToset:PROGress?",
    "calibrate": lambda: ":CALibrate",
    "calibrate_progress?": lambda: ":CALibrate:PROGress?",
    "run": lambda: ":RUN",
    "stop": lambda: ":STOP",
}

OWON_SCPI = {
    "HORIZONTAL": HORIZONTAL,
    "CHANNEL": CHANNEL,
    "ACQUIRE": ACQUIRE,
    "TRIGGER": TRIGGER,
    "LAN": LAN,
    "WILAN": WILAN,
    "WAVEFORM": WAVEFORM,
    "MEASURE": MEASURE,
    "FUNCTION": FUNCTION,
    "MULTIMETER": MULTIMETER,
    "SYSTEM": SYSTEM,
}
