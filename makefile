run-gateway:
    python3 -m gateway_service.app

run-llm:
    python3 -m llm_service.app

run-all:
    python3 -m gateway_service.app &
    python3 -m llm_service.app &
    python3 -m scraper_service.app &
    python3 -m verification_service.app

