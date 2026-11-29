
from dataclasses import dataclass


@dataclass
class CalorieTargets:
    bmr: int
    tdee: int
    target_calories: int
    target_protein_g: int
    target_fat_g: int
    target_carbs_g: int
    bmi: float
    recommended_weekly_change_kg: float


class CalorieCalculator:
    """Расчёт калорий и БЖУ."""

    # Базовый уровень активности без учёта тренировок.
    BASE_ACTIVITY_FACTOR = 1.2

    # Среднее количество шагов для каждой категории.
    DAILY_STEPS = {
        "under_3000": 1500,
        "3000-5000": 4000,
        "5000-8000": 6500,
        "8000-12000": 10000,
        "over_12000": 14000,
    }

    # Дополнительный расход на один шаг сверх базовых 3000.
    STEP_CALORIES_FACTOR = 0.0004

    # Дополнительный расход при физической работе.
    PHYSICAL_WORK_CALORIES = 250

    # Количество тренировок в неделю.
    TRAINING_FREQUENCY = {
        "0": 0,
        "1-2": 1.5,
        "3-4": 3.5,
        "5-6": 5.5,
        "7+": 7,
    }

    # Средняя продолжительность одной тренировки, минуты.
    TRAINING_DURATION = {
        "0-30": 15,
        "30-60": 45,
        "60-90": 75,
        "90-120": 105,
        "120+": 120,
    }

    # Коэффициент интенсивности тренировок.
    # 5 MET — условная умеренная нагрузка.
    TRAINING_MET = 5.0

    # Изменение калорийности под цель.
    GOAL_ADJUSTMENTS = {
        "lean_bulk": 0.075,
        "mass_gain": 0.12,
        "maintenance": 0.0,
        "weight_loss": -0.15,
    }

    @staticmethod
    def bmi(height_cm: float, weight_kg: float) -> float:
        if height_cm <= 0 or weight_kg <= 0:
            raise ValueError("Рост и вес должны быть больше нуля.")
        return round(weight_kg / ((height_cm / 100) ** 2), 1)

    @staticmethod
    def recommended_weekly_change(goal_type: str) -> float:
        return {
            "weight_loss": -0.5,
            "maintenance": 0.0,
            "lean_bulk": 0.25,
            "mass_gain": 0.35,
        }.get(goal_type, 0.0)

    @classmethod
    def calculate(
        cls,
        sex: str,
        age: int,
        height_cm: float,
        weight_kg: float,
        activity_level: str,
        training_duration: str,
        daily_activity: str,
        goal_type: str,
    ) -> CalorieTargets:

        # Проверка входных данных.
        if age < 18:
            raise ValueError(
                "Расчёт предназначен для пользователей от 18 лет."
            )

        if sex not in ("male", "female"):
            raise ValueError("Неизвестный пол.")

        if height_cm <= 0 or weight_kg <= 0:
            raise ValueError("Рост и вес должны быть больше нуля.")

        if activity_level not in cls.TRAINING_FREQUENCY:
            raise ValueError("Неизвестный уровень тренировок.")

        if training_duration not in cls.TRAINING_DURATION:
            raise ValueError("Неизвестная продолжительность тренировки.")

        if daily_activity not in cls.DAILY_STEPS and daily_activity != "physical_work":
            raise ValueError("Неизвестный уровень повседневной активности.")

        if goal_type not in cls.GOAL_ADJUSTMENTS:
            raise ValueError("Неизвестная цель.")

        # 1. Базовый обмен веществ.
        bmr = (
            10 * weight_kg
            + 6.25 * height_cm
            - 5 * age
        )

        if sex == "male":
            bmr += 5
        else:
            bmr -= 161

        # 2. Базовый расход без тренировок.
        base_expenditure = bmr * cls.BASE_ACTIVITY_FACTOR

        # 3. Дополнительный расход от повседневной активности.
        if daily_activity == "physical_work":
            daily_extra = cls.PHYSICAL_WORK_CALORIES
        else:
            steps = cls.DAILY_STEPS[daily_activity]

            additional_steps = max(0, steps - 3000)

            daily_extra = (
                additional_steps
                * weight_kg
                * cls.STEP_CALORIES_FACTOR
            )

        # 4. Расход на тренировки.
        frequency = cls.TRAINING_FREQUENCY[activity_level]

        duration_minutes = cls.TRAINING_DURATION[
            training_duration
        ]

        # Чистый расход сверх состояния покоя.
        calories_per_workout = (
            (cls.TRAINING_MET - 1)
            * 3.5
            * weight_kg
            / 200
            * duration_minutes
        )

        weekly_training_calories = (
            calories_per_workout * frequency
        )

        average_daily_training_calories = (
            weekly_training_calories / 7
        )

        # 5. Общий суточный расход.
        tdee = (
            base_expenditure
            + daily_extra
            + average_daily_training_calories
        )

        # 6. Корректировка под цель.
        adjustment = cls.GOAL_ADJUSTMENTS[goal_type]

        target_calories = tdee * (1 + adjustment)

        # 7. Расчёт белков.
        protein_factor = (
            1.6 if goal_type == "maintenance" else 1.8
        )

        protein = weight_kg * protein_factor

        # 8. Расчёт жиров.
        fat = weight_kg * 0.8

        # 9. Углеводы — оставшиеся калории.
        remaining_calories = (
            target_calories
            - protein * 4
            - fat * 9
        )

        if remaining_calories < 0:
            raise ValueError(
                "Недостаточно калорий для выбранного "
                "распределения БЖУ."
            )

        carbs = remaining_calories / 4

        return CalorieTargets(
            bmr=round(bmr),
            tdee=round(tdee),
            target_calories=round(target_calories / 10) * 10,
            target_protein_g=round(protein),
            target_fat_g=round(fat),
            target_carbs_g=round(carbs),
            bmi=cls.bmi(height_cm, weight_kg),
            recommended_weekly_change_kg=cls.recommended_weekly_change(goal_type),
        )
