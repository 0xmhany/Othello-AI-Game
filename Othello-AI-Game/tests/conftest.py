import os

# Run Qt without a display so the GUI tests also work on CI / servers.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
