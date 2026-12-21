from hookperch.server import create_app_or_exit, load_config_or_exit, start_background_work
from hookperch.translation import detect_system_language

language = detect_system_language()
config = load_config_or_exit(language)
application = create_app_or_exit(config, language)
start_background_work(config)
