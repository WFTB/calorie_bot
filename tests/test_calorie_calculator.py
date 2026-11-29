import pytest

from bot.services.calorie_calculator import CalorieCalculator


def test_calorie_calculation_for_male():
    result = CalorieCalculator.calculate(
        sex="male",
        age=30,
        height_cm=180,
        weight_kg=80,
        activity_level="3-4",
        training_duration="60-90",
        daily_activity="5000-8000",
        goal_type="maintenance",
    )

    assert result.bmr == 1780
    assert result.tdee == 2458
    assert result.target_calories == 2460
    assert result.target_protein_g == 128
    assert result.target_fat_g == 64
    assert result.target_carbs_g == 342


def test_calorie_calculation_for_female_weight_loss():
    result = CalorieCalculator.calculate(
        sex="female",
        age=25,
        height_cm=165,
        weight_kg=60,
        activity_level="1-2",
        training_duration="30-60",
        daily_activity="3000-5000",
        goal_type="weight_loss",
    )

    assert result.bmr == 1345
    assert result.target_calories == 1430
    assert result.target_protein_g == 108
    assert result.target_fat_g == 48


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        (
            {
                "sex": "male",
                "age": 17,
                "height_cm": 180,
                "weight_kg": 80,
                "activity_level": "0",
                "training_duration": "0-30",
                "daily_activity": "under_3000",
                "goal_type": "maintenance",
            },
            "от 18 лет",
        ),
        (
            {
                "sex": "other",
                "age": 30,
                "height_cm": 180,
                "weight_kg": 80,
                "activity_level": "0",
                "training_duration": "0-30",
                "daily_activity": "under_3000",
                "goal_type": "maintenance",
            },
            "пол",
        ),
        (
            {
                "sex": "male",
                "age": 30,
                "height_cm": 0,
                "weight_kg": 80,
                "activity_level": "0",
                "training_duration": "0-30",
                "daily_activity": "under_3000",
                "goal_type": "maintenance",
            },
            "Рост и вес",
        ),
    ],
)
def test_invalid_calorie_input(kwargs, message):
    with pytest.raises(ValueError, match=message):
        CalorieCalculator.calculate(**kwargs)


def test_calorie_result_contains_bmi_and_weekly_change():
    result = CalorieCalculator.calculate(
        sex="male",
        age=30,
        height_cm=180,
        weight_kg=81,
        activity_level="1-2",
        training_duration="30-60",
        daily_activity="5000-8000",
        goal_type="lean_bulk",
    )

    assert result.bmi == 25.0
    assert result.recommended_weekly_change_kg == 0.25
