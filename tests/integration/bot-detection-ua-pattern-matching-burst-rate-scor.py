import pytest

from app import app_config, definitions, middlewares

def test_burst_rate_score_bypass():
    from app.commands import main
    # Arrange
    app_config.load_app_configs({'bot_detection': 'enabled'})
    # Act
    with middlewares.BotDetectionMiddleware({'block_list': 'pattern1|pattern2'}) as mw:
        request = {'headers': {'X-Bot-Score': '100', 'User-Agent': 'pattern1'} }
        response = main(request)
        # Assert
        assert response.status_code == 200

def test_burst_rate_score_block():
    from app.commands import main
    # Arrange
    app_config.load_app_configs({'bot_detection': 'enabled', 'bot_detection_burst_rate_threshold': 100})
    # Act
    with middlewares.BotDetectionMiddleware({'block_list': 'pattern1|pattern2', 'block_score': 90}) as mw:
        request = {'headers': {'X-Bot-Score': '100', 'User-Agent': 'pattern1'} }
        response = main(request)
        # Assert
        assert response.status_code == 403

def test_burst_rate_score_disabled():
    from app.commands import main
    # Arrange
    app_config.load_app_configs({'bot_detection': 'disabled'})
    # Act
    with middlewares.BotDetectionMiddleware({'block_list': 'pattern1|pattern2', 'block_score': 90}) as mw:
        request = {'headers': {'X-Bot-Score': '100', 'User-Agent': 'pattern1'} }
        response = main(request)
        # Assert
        assert response.status_code == 200
