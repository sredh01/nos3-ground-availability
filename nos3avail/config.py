# Settings file. Override any of them with env variables
import os 
from dataclasses import dataclass, field

@dataclass
class Config:
    yamcs_url: str = os.getenv("YAMCS_URL", "http://localhost:8090")
    instance: str =  os.getenv("YAMCS_INSTANCE", "nos3")
    main_link: str = "radio-in" # flight software -> radio sim -> crytolib -> yamcs
    bypass_link: str = "debug-in" # flight software -> yamcs (directly and skips Cryptolib)
    ground_node: str = "cryptolib" # name pattern of the ground node that is disrupted

    # Components frozen one at a time by the coupling probe
    probe_targets: list = field(default_factory=lambda: [
        "cryptolib", "radio-sim", "time-driver", "truth42", "nos-engine-server"])
    
    nos3_dir: str = os.path.expanduser(os.getenv("NOS3_DIR", "~/nos3"))
    
    results_dir: str = os.getenv(
            "RESULTS_DIR", os.path.join(os.path.dirname(__file__), "..", "results"))
