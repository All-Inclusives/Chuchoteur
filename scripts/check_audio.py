import sounddevice as sd
for label, kwargs in [("defaut", {}), ("WASAPI", {"device": 17})]:
    try:
        sd.check_output_settings(samplerate=24000, channels=1, dtype="int16", **kwargs)
        print(label, "24k mono int16: OK")
    except Exception as e:
        print(label, "24k mono int16: KO", e)
print("default device:", sd.query_devices(kind="output")["name"], sd.query_devices(kind="output")["default_samplerate"])
