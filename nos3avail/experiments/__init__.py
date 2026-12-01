# Each experiment module defines NAME, HELP, add_arguments(parser) and run(args, cfg).
from . import freeze, probe, crash

ALL = [freeze, probe, crash]
