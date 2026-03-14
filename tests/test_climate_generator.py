"""Tests for Climate Generator (T-P4-049 Phase 5.4)"""
import pytest
from dataclasses import dataclass
from src.core.climate_generator import ClimateGenerator


@dataclass
class MockPoint:
    """Mock MemoryPoint for testing."""
    metadata: dict


def test_generate_scary():
    """Проверяет генерацию страшного описания."""
    generator = ClimateGenerator()
    
    state = {"arousal": 0.8, "valence": 0.2, "trust": 0.5, "curiosity": 0.5}
    description = generator.generate(state)
    
    assert "темно" in description.lower() or "звук" in description.lower()


def test_generate_calm():
    """Проверяет генерацию спокойного описания."""
    generator = ClimateGenerator()
    
    state = {"arousal": 0.2, "valence": 0.5, "trust": 0.8, "curiosity": 0.5}
    description = generator.generate(state)
    
    assert "тепло" in description.lower() or "уютно" in description.lower()


def test_generate_curious():
    """Проверяет генерацию любопытного описания."""
    generator = ClimateGenerator()
    
    state = {"arousal": 0.5, "valence": 0.5, "trust": 0.5, "curiosity": 0.8}
    description = generator.generate(state)
    
    assert "свет" in description.lower() or "новые" in description.lower()


def test_weather_persistence():
    """Проверяет плавное изменение погоды."""
    generator = ClimateGenerator()
    generator.reset_weather(0.5)
    
    # First call with high valence
    state1 = {"arousal": 0.3, "valence": 0.9, "trust": 0.5, "curiosity": 0.5}
    generator.generate(state1)
    weather1 = generator.get_current_weather()
    
    # Second call with high valence
    generator.generate(state1)
    weather2 = generator.get_current_weather()
    
    # Weather should increase gradually
    assert weather2 > weather1
    assert weather2 < 1.0  # Not instant jump


def test_weather_inertia():
    """Проверяет инерцию погоды."""
    generator = ClimateGenerator()
    generator.reset_weather(0.8)  # Start high
    
    # Single call with low valence
    state = {"arousal": 0.5, "valence": 0.2, "trust": 0.5, "curiosity": 0.5}
    generator.generate(state)
    
    weather = generator.get_current_weather()
    
    # Should still be relatively high due to inertia
    assert weather > 0.5


def test_environment_weather_from_points():
    """Проверяет влияние видимых точек на погоду."""
    generator = ClimateGenerator()
    generator.reset_weather(0.5)
    
    # Points with positive sentiment
    points = [
        MockPoint(metadata={"sentiment": 0.8}),
        MockPoint(metadata={"sentiment": 0.6})
    ]
    
    state = {"arousal": 0.5, "valence": 0.5, "trust": 0.5, "curiosity": 0.5}
    generator.generate(state, visible_points=points)
    
    weather = generator.get_current_weather()
    
    # Weather should be influenced by positive points
    assert weather > 0.5


def test_get_current_weather():
    """Проверяет получение текущей погоды."""
    generator = ClimateGenerator()
    
    weather = generator.get_current_weather()
    assert 0.0 <= weather <= 1.0
    assert weather == 0.5  # Default


def test_reset_weather():
    """Проверяет сброс погоды."""
    generator = ClimateGenerator()
    
    generator.reset_weather(0.8)
    assert generator.get_current_weather() == 0.8
    
    generator.reset_weather(0.2)
    assert generator.get_current_weather() == 0.2


def test_reset_weather_clamps():
    """Проверяет что reset_weather ограничивает значения."""
    generator = ClimateGenerator()
    
    generator.reset_weather(1.5)
    assert generator.get_current_weather() == 1.0
    
    generator.reset_weather(-0.5)
    assert generator.get_current_weather() == 0.0


def test_neutral_description():
    """Проверяет нейтральное описание."""
    generator = ClimateGenerator()
    generator.reset_weather(0.5)
    
    state = {"arousal": 0.5, "valence": 0.5, "trust": 0.5, "curiosity": 0.5}
    description = generator.generate(state)
    
    assert "спокойн" in description.lower() or "ничего" in description.lower()


def test_pleasant_description():
    """Проверяет приятное описание при высокой погоде."""
    generator = ClimateGenerator()
    generator.reset_weather(0.9)
    
    state = {"arousal": 0.5, "valence": 0.5, "trust": 0.5, "curiosity": 0.5}
    description = generator.generate(state)
    
    # Should get pleasant description due to high weather
    assert "приятн" in description.lower() or "ветерок" in description.lower()


def test_gloomy_description():
    """Проверяет мрачное описание при низкой погоде."""
    generator = ClimateGenerator()
    generator.reset_weather(0.1)
    
    state = {"arousal": 0.5, "valence": 0.5, "trust": 0.5, "curiosity": 0.5}
    description = generator.generate(state)
    
    # Should get gloomy description due to low weather
    assert "пасмурн" in description.lower() or "тяжёл" in description.lower()
