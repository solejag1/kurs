"""
Модульные тесты для бизнес-логики бронирований.

Запуск: pytest tests/ -v
"""

import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from app.schemas.schemas import BookingCreate


class TestBookingValidation:
    """Тесты валидации данных бронирования через Pydantic-схемы."""

    def test_booking_date_must_be_future(self):
        """Бронирование в прошлом должно вызывать ошибку валидации."""
        from pydantic import ValidationError
        with pytest.raises(ValidationError) as exc_info:
            BookingCreate(
                table_id=1,
                booking_date=datetime.now() - timedelta(hours=1),  # В прошлом!
                guests_count=2,
            )
        assert "будущем" in str(exc_info.value)

    def test_guests_count_must_be_positive(self):
        """Количество гостей должно быть >= 1."""
        from pydantic import ValidationError
        with pytest.raises(ValidationError):
            BookingCreate(
                table_id=1,
                booking_date=datetime.now() + timedelta(hours=1),
                guests_count=0,  # Некорректно!
            )

    def test_valid_booking_data(self):
        """Корректные данные должны проходить валидацию."""
        booking = BookingCreate(
            table_id=1,
            booking_date=datetime.now() + timedelta(hours=2),
            guests_count=4,
            duration_minutes=90,
            special_requests="Столик у окна",
        )
        assert booking.guests_count == 4
        assert booking.duration_minutes == 90
        assert booking.special_requests == "Столик у окна"


class TestAvailabilityLogic:
    """Тесты логики проверки доступности столиков."""

    def test_no_overlap_different_times(self):
        """
        Два бронирования в разное время — нет конфликта.
        
        [10:00 — 12:00]  <- существующее
                           [13:00 — 15:00]  <- новое
        """
        existing_start = datetime(2025, 6, 1, 10, 0)
        existing_end = existing_start + timedelta(hours=2)

        new_start = datetime(2025, 6, 1, 13, 0)
        new_end = new_start + timedelta(hours=2)

        # Нет пересечения если: new_start >= existing_end OR new_end <= existing_start
        has_conflict = not (new_start >= existing_end or new_end <= existing_start)
        assert has_conflict is False

    def test_overlap_partial(self):
        """
        Частичное перекрытие — конфликт.
        
        [10:00 — 12:00]  <- существующее
              [11:00 — 13:00]  <- новое
        """
        existing_start = datetime(2025, 6, 1, 10, 0)
        existing_end = existing_start + timedelta(hours=2)

        new_start = datetime(2025, 6, 1, 11, 0)
        new_end = new_start + timedelta(hours=2)

        has_conflict = not (new_start >= existing_end or new_end <= existing_start)
        assert has_conflict is True

    def test_overlap_full(self):
        """
        Полное перекрытие — конфликт.
        
        [10:00 ——————————————— 14:00]
            [11:00 — 13:00]
        """
        existing_start = datetime(2025, 6, 1, 10, 0)
        existing_end = existing_start + timedelta(hours=4)

        new_start = datetime(2025, 6, 1, 11, 0)
        new_end = new_start + timedelta(hours=2)

        has_conflict = not (new_start >= existing_end or new_end <= existing_start)
        assert has_conflict is True

    def test_adjacent_bookings_no_conflict(self):
        """
        Бронирования вплотную (одно заканчивается, другое начинается) — нет конфликта.
        
        [10:00 — 12:00]
                        [12:00 — 14:00]
        """
        existing_start = datetime(2025, 6, 1, 10, 0)
        existing_end = existing_start + timedelta(hours=2)

        new_start = datetime(2025, 6, 1, 12, 0)  # Начинается ровно когда заканчивается предыдущее
        new_end = new_start + timedelta(hours=2)

        has_conflict = not (new_start >= existing_end or new_end <= existing_start)
        assert has_conflict is False


class TestPasswordSecurity:
    """Тесты безопасности паролей."""

    def test_password_hash_is_not_plaintext(self):
        """Хеш пароля не должен содержать исходный пароль."""
        from app.core.security import get_password_hash
        password = "mysecretpassword"
        hashed = get_password_hash(password)
        assert password not in hashed
        assert hashed.startswith("$2b$")  # bcrypt формат

    def test_verify_correct_password(self):
        """Правильный пароль должен проходить проверку."""
        from app.core.security import get_password_hash, verify_password
        password = "testpassword123"
        hashed = get_password_hash(password)
        assert verify_password(password, hashed) is True

    def test_verify_wrong_password(self):
        """Неправильный пароль должен отклоняться."""
        from app.core.security import get_password_hash, verify_password
        hashed = get_password_hash("correctpassword")
        assert verify_password("wrongpassword", hashed) is False

    def test_jwt_token_creation_and_decoding(self):
        """JWT токен должен создаваться и декодироваться корректно."""
        from app.core.security import create_access_token, decode_token
        token = create_access_token(data={"sub": "42"})
        assert token is not None

        payload = decode_token(token)
        assert payload is not None
        assert payload["sub"] == "42"

    def test_invalid_jwt_token(self):
        """Невалидный токен должен возвращать None."""
        from app.core.security import decode_token
        assert decode_token("invalid.token.here") is None
        assert decode_token("") is None
