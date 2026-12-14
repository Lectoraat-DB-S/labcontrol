"""Parameter definitions for OWON VDS6000/VDS2000 SCPI commands.

Values/ranges are transcribed from the OWON programming manual v1.0.4
(02 Dec 2020). Lists are validation/reference data; the command builders do
not automatically validate values against these lists.
"""

HORIZONTAL = {
    "scale": [
        "1.0ns", "2.0ns", "5.0ns", "10ns", "20ns", "50ns", "100ns", "200ns", "500ns",
        "1.0us", "2.0us", "5.0us", "10us", "20us", "50us", "100us", "200us", "500us",
        "1.0ms", "2.0ms", "5.0ms", "10ms", "20ms", "50ms", "100ms", "200ms", "500ms",
        "1.0s", "2.0s", "5.0s", "10s", "20s", "50s", "100s",
    ],
    "offset": {
        "type": "real", "range": "model/timebase dependent; divisions", "default": 0,
        "range_notes": {
            "rightward_negative_divisions": "- memory_depth / 2 / (sampling_rate * timebase)",
            "leftward_positive_divisions": "50,000,000 / (sampling_rate * timebase)",
        },
    },
}

CHANNEL = {
    "channel": [1, 2, 3, 4],  # CH3/CH4 only on VDS6074/A, VDS6104/A, VDS6104P
    "bandwidth": ["OFF", "20M"],
    "display": ["OFF", "ON"],
    "coupling": ["AC", "DC", "GND"],
    "scale": ["2mv", "5mv", "10mv", "20mv", "50mv", "100mv", "200mv", "500mv", "1v", "2v", "5v"],
    "offset": {
        "type": "real",
        "range_by_scale_div": {
            "2mv": [-1000, 1000], "5mv": [-400, 400], "10mv": [-200, 200],
            "20mv": [-100, 100], "50mv": [-40, 40], "100mv": [-200, 200],
            "200mv": [-100, 100], "500mv": [-40, 40], "1v": [-40, 40],
            "2v": [-20, 20], "5v": [-8, 8],
        },
    },
    "inverse": ["OFF", "ON"],
    "defaults": {"bandwidth": "OFF", "display": "ON", "coupling": "AC", "scale": "1v", "inverse": "OFF"},
}

ACQUIRE = {
    "mode": ["SAMPle", "PEAK"],
    "depth": ["1K", "10K", "100K", "1M", "10M", "25M", "50M", "100M", "250M"],
    "depth_model_note": "25M/50M/100M/250M only for VDS6102P and VDS6104P",
    "precision": [8, 12, 14],
    "defaults": {"mode": "SAMPle", "depth": "1K", "precision": 8},
}

TRIGGER = {
    "status": ["AUTO", "STOP", "SCAN", "TRIG"],
    "type": ["SINGle"],
    "mode": ["EDGE", "VIDeo", "PULSe", "SLOPe"],
    "sweep": ["AUTO", "NORMal", "SINGle"],
    "holdoff": {"type": "real", "min": "100ns", "max": "10s", "default": "100ns"},
    "channel": ["CH1", "CH2", "CH3", "CH4"],  # CH3/CH4 model dependent as above
    "edge_coupling": ["DC", "AC", "HF"],
    "edge_slope": ["RISE", "FALL"],
    "edge_level": {"type": "real", "range": "±5 divisions - OFFSET (Div)", "default": 0},
    "video_standard": ["PAL", "SECam", "NTSC"],
    "video_sync": ["LINE", "FIELd", "ODD", "EVEN", "LNUM"],
    "video_line": {"type": "integer", "range": {"NTSC": [1, 525], "PAL": [1, 625], "SECam": [1, 625]}, "default": 1},
    "slope_voltage": {"type": "real", "range": "depends on vertical scale", "default": None},
    "slope_time": {"type": "time/string", "min": "30ns", "max": "10s", "default": "30ns"},
    "slope_when": ["PGReater", "PLESs", "PGLess", "NGReater", "NLESs", "NGLess"],
    "pulse_time": {"type": "time/string", "min": "30ns", "max": "10s", "default": "30ns"},
    "pulse_coupling": ["DC", "AC", "HF"],
    "pulse_when": ["PGReater", "PLESs", "PGLess", "NGReater", "NLESs", "NGLess"],
    "defaults": {"type": "SINGle", "mode": "EDGE", "sweep": "AUTO", "edge_source": "CH1", "edge_coupling": "DC", "edge_slope": "RISE"},
}

LAN = {
    "device": ["eth0", "eth1", "wlan0"],
    "protocol": ["STATIC", "DHCP"],
    "ip_address": "IPv4 address; manual's stated octet constraints apply",
    "mask": "IPv4 subnet mask; static configuration",
    "gateway": "IPv4 address",
    "dns": "IPv4 address",
    "port": {"type": "integer", "min": 0, "max": 65535, "default": 8866},
    "defaults": {"device": "eth0", "protocol": "STATIC", "ip_address": "192.168.1.172", "mask": "255.255.255.0", "gateway": "192.168.1.1", "dns": "192.168.1.1", "port": 8866},
}

WILAN = {
    "mode": ["STA", "AP"],
    "protocol": ["STATIC", "DHCP"],  # STA mode only
    "ip_address_selectors": ["SETTING", "AP", "STA"],
    "ssid": {"type": "string", "max_bytes": 20, "default": "OWON + device serial number"},
    "ssid_selectors": ["SETTING", "AP", "STA"],
    "psk": {"type": "string", "min_bytes": 8, "max_bytes": 20, "default": "OWON + device serial number"},
    "psk_selectors": ["SETTING", "AP", "STA"],
    "defaults": {"mode": "AP", "protocol": "DHCP"},
    "note": "WLAN setting changes become effective after :WLAN:RESTart.",
}

WAVEFORM = {
    "range_offset": {"type": "integer", "min": 0, "max": "10M"},
    "range_size": {"type": "integer", "min": 1, "max": "256k"},
    "fetch_data_type": "16-bit signed integer; 2 bytes per point",
    "data_format": "TMC block header #N<ASCII byte-count> followed by payload",
    "notes": [
        "DATA? returns processed/interpolated or compressed waveform data.",
        "BEGin/PREamble/RANGe/FETCh/END read original (unprocessed) data.",
        "At deep memory, read in chunks; the manual states a maximum transfer length of 256k per read.",
        "Always issue END after a BEGin read sequence to release data-consistency protection.",
        "Binary packet fields below are little-endian (low byte at low address).",
    ],
    "packet_layout": {
        "tmc_header": "#N followed by N ASCII decimal digits giving payload byte count",
        "sync_start": {"offset": 0, "bytes": 8, "value": "0x090906060A0A0550"},
        "parameter_bytes_N1": {"offset": 10, "bytes": 2},
        "running_status": {"offset": 12, "bytes": 2, "codes": {0: "Auto", 1: "Trig'd", 2: "Stop", 3: "Ready", 4: "Scan", 5: "Error"}},
        "vertical_resolution": {"offset": 14, "bytes": 2, "bits": [8, 12, 14]},
        "waveform_channel_count_n1": {"offset": 16, "bytes": 2, "empty_marker": "0xFFFF"},
        "points_per_channel_n2": {"offset": 18, "bytes": 4},
        "overlap_count_n3": {"offset": 22, "bytes": 2},
        "reserved_n4": {"offset": 24, "bytes": 2},
        "reserved_n5": {"offset": 26, "bytes": 4},
        "waveform_forming_method": {"offset": 30, "bytes": 2, "codes": {0: "normal point-by-point", 1: "compressed four-point-by-four-point", 2: "discrete", 3: "Vpp normal", 4: "Vpp discrete", 255: "recorded data"}},
        "scan_mode_flag": {"offset": 32, "bytes": 2, "codes": {0: "normal", 1: "scan"}},
        "scan_scroll_count": {"offset": 34, "bytes": 4},
        "waveform_segments": "N1+14 onward: repeated channel identifier (2 bytes; CH1=0, CH2=1, CH3=2, CH4=3) followed by n2 signed 16-bit samples; repeats for channels and overlaps.",
        "data_separator": {"offset_from_N1_N2": "N1+N2+12", "bytes": 4, "value": "0x0A0A0550"},
        "sync_end": {"offset_from_N1_N2_N3": "N1+N2+N3+18", "bytes": 8, "value": "0x0906060905A0050A"},
        "overlap_payload_bytes_N2": "n3 * n1 * (n2 * 2 + 2)",
        "reserved_payload_bytes_N3": "n4 * (n5 * 2 + 2)",
    },
    "metadata_offsets": {
        "frequency_counter_counts": {"CH1": 38, "CH2": 42, "CH3": 46, "CH4": 50},
        "frequency_counter_reference_counts": {"CH1": 54, "CH2": 58, "CH3": 62, "CH4": 66},
        "overflow_flags": {"offset": 70, "bytes": 2, "bits": {"CH1": 0, "CH2": 1, "CH3": 2, "CH4": 3}},
        "adc_minimum": {"CH1": 72, "CH2": 74, "CH3": 76, "CH4": 78},
        "adc_maximum": {"CH1": 80, "CH2": 82, "CH3": 84, "CH4": 86},
        "adc_average": {"CH1": 88, "CH2": 90, "CH3": 92, "CH4": 94},
        "channel_trigger_type": {"offset": 96, "bytes": 2},
        "system_clock_hz": {"offset": 98, "bytes": 4},
        "acquisition_channel_scales": {"offset": 260, "bytes_each": 2},
        "acquisition_channel_zero_offsets": {"offset": 268, "bytes_each": 4, "type": "float divisions"},
        "channel_working_status": {"offset": 284, "bytes": 2},
        "channel_coupling": {"offset": 286, "bytes": 2, "codes": {0: "DC", 1: "AC", 2: "GND"}},
        "bandwidth_limit": {"offset": 288, "bytes": 2, "codes": {0: "full bandwidth", 1: "20M"}},
        "probe_attenuation": {"offset": 290, "bytes": 2, "codes": {0: "1:1", 1: "1:10", 2: "1:100"}},
        "waveform_invert": {"offset": 292, "bytes": 2, "codes": {0: "OFF", 1: "INVERT"}},
        "timebase_index": {"offset": 294, "bytes": 2},
        "horizontal_trigger_time_us": {"offset": 296, "bytes": 4, "type": "float"},
        "processed_horizontal_trigger_time_us": {"offset": 300, "bytes": 4, "type": "float"},
        "recording_depth_index": {"offset": 304, "bytes": 4},
        "sampling_rate_mhz": {"offset": 316, "bytes": 4, "type": "float"},
        "screen_start_coordinate": {"offset": 524, "bytes": 4},
        "screen_end_coordinate": {"offset": 528, "bytes": 4},
        "interpolation_flag": {"offset": 540, "bytes": 4},
        "sample_interval_us": {"offset": 548, "bytes": 4, "type": "float"},
        "interpolated_horizontal_offset": {"offset": 552, "bytes": 4},
        "realtime_channel_scales": {"offset": 768, "bytes_each": 2},
        "realtime_channel_zero_offsets": {"offset": 776, "bytes_each": 4, "type": "float divisions"},
    },
    "sampling_rate": {
        "rule": "If max_rate > samples_per_division / timebase, rate = samples_per_division / timebase; otherwise rate = max_rate.",
        "max_rate_sa_per_s": {
            "8_bit": {"single": "1G", "dual": "500M", "quad": "250M"},
            "12_bit": {"single": "500M", "dual": "250M", "quad": "125M"},
            "14_bit": {"single": "125M", "dual": "125M", "quad": "125M"},
        },
        "samples_per_division_by_record_length": {"1K": 50, "10K": 500, "100K": 5000, "1M": 50000, "10M": 500000, "25M": 1250000, "50M": 2500000, "100M": 5000000, "250M": 12500000},
    },
    "calculation_formulas": {
        "frequency_counter_hz": "system_clock_hz * channel_frequency_count / channel_reference_count",
        "channel_voltage_v": "(ADC_data / 6400 - channel_zero_offset) * channel_volt_scale",
        "display_vertical_divisions": "(ADC_data / 6400 - acquisition_zero_offset) * (acquisition_volt_scale / realtime_volt_scale) + realtime_zero_offset",
        "realtime_display_vertical_divisions": "ADC_data / 6400",
    },
}

MEASURE = {
    "display": ["ON", "OFF"],
    "timer": {"type": "real seconds", "min": "20ms", "default": "200ms"},
    "source": ["CH1", "CH2", "CH3", "CH4"],  # CH3/CH4 model dependent
    "overflow": ["TRUE", "FALSE"],
    "items": [
        "VMAX", "VMIN", "VPP", "VTOP", "VBASE", "VAMP", "VAVG", "VRMS", "CRMS",
        "OVERshoot", "PREShoot", "PERiod", "FREQuency", "RTIMe", "FTIMe", "PWIDth",
        "NWIDth", "AREA", "CARea", "PDUTy", "NDUTy", "PPULsecount", "NPULsecount",
        "REDGecount", "FEDGecount",
    ],
    "between_channel_items": [
        "RDELay", "FDELay", "RPHase", "FPHase", "FRRDelay", "FRFDelay", "FFRDelay",
        "FFFDelay", "LRRDelay", "LRFDelay", "LFRDelay", "LFFDelay",
    ],
    "between_channel_channels": [1, 2, 3, 4],
    "invalid_measurement_result": "9.900000e+36",
    "defaults": {"display": "OFF", "timer": "200ms", "source": "CH1"},
}

FUNCTION = {
    "waveform": ["SINE", "SQUare", "RAMP", "PULSe", "DC", "TRIGout"],
    "frequency_hz": {
        "SINE": [0.1, 5_000_000], "SQUare": [0.1, 200_000],
        "RAMP": [1, 10_000], "PULSe": [1, 10_000],
        "note": "Not available for DC or TRIGout; square rise/fall <200ns; ramp rise/fall >=5us; pulse minimum width >=5us",
    },
    "amplitude_vpp": {"min": "10mVpp", "max": "5Vpp", "default": 1.0, "note": "Not available for DC waveform"},
    "offset_v": "±(2.5 Vpk - waveform amplitude Vpp/2)",
    "ramp_symmetry_percent": {"min": 0.0, "max": 100.0, "default": 50.0, "type": "integer per manual table; example/return are floating point"},
    "pulse_duty_percent": {"min": 0.0, "max": 100.0, "default": 50.0},
    "model_note": "Function generator commands documented for VDS6102/A and VDS6102P only.",
}

MULTIMETER = {
    "voltage_scale": ["mV", "V"],
    "voltage_dc_ranges": {"mV": ["auto", "20mV", "200mV"], "V": ["auto", "2V", "20V", "200V", "1000V"]},
    "voltage_ac_ranges": {"mV": ["auto", "20mV", "200mV"], "V": ["auto", "2V", "20V", "200V", "750V"]},
    "current_scale": ["uA", "mA", "A"],
    "current_ranges": {"uA": ["auto", "200uA", "2000uA"], "mA": ["auto", "20mA", "200mA"], "A": ["20A"]},
    "resistance_ranges": ["auto", "200ohm", "2kohm", "20kohm", "200kohm", "2mohm", "20mohm", "200mohm"],
    "continuity_fixed_range": "200ohm",
    "diode_fixed_range": "2V",
    "capacitance_auto_ranges": ["2nF", "20nF", "200nF", "2uF", "20uF", "200uF", "2mF", "20mF"],
    "temperature_units": ["C", "F"],
    "model_note": "DMM commands documented for the DMM-option device; manual identifies VDS6102DMM at publication.",
}

SYSTEM = {
    "idn?": "*IDN?",
    "reset": "*RST",
    "autoset_progress": {"min": 1, "max": 100, "complete": 100},
    "calibrate_progress": {"min": 1, "max": 100, "complete": 100},
    "run": ":RUN",
    "stop": ":STOP",
}

# Kept as separate maps, mirroring vdsCommands.py's subsystem layout.
OWON_PARAM = {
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
