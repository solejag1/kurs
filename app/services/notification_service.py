"""
Сервис уведомлений.

Отправляет email при создании/изменении бронирования.
Если SMTP не настроен — просто логирует в консоль (удобно для разработки).
"""

import logging
from typing import Optional

from app.core.config import settings
from app.models.models import Booking, Table, User

logger = logging.getLogger(__name__)


class NotificationService:

    @staticmethod
    async def send_booking_confirmation(
        user: User,
        booking: Booking,
        table: Table,
    ) -> bool:
        """
        Отправляет подтверждение бронирования на email пользователя.
        Возвращает True если успешно, False если нет.
        """
        subject = f"Бронирование #{booking.id} подтверждено"
        body = NotificationService._build_confirmation_email(user, booking, table)

        if settings.SMTP_HOST and settings.SMTP_USER:
            return await NotificationService._send_email(user.email, subject, body)
        else:
            # В режиме разработки просто выводим в лог
            logger.info(f"[EMAIL MOCK] To: {user.email}\nSubject: {subject}\n{body}")
            return True

    @staticmethod
    async def send_booking_cancellation(user: User, booking: Booking) -> bool:
        """Уведомление об отмене бронирования."""
        subject = f"Бронирование #{booking.id} отменено"
        body = f"""
Здравствуйте, {user.full_name}!

Ваше бронирование #{booking.id} было отменено.

Дата: {booking.booking_date.strftime('%d.%m.%Y %H:%M')}
Количество гостей: {booking.guests_count}

Если вы хотите сделать новое бронирование, посетите наш сайт.

С уважением,
Команда Restaurant Booking
        """.strip()

        if settings.SMTP_HOST and settings.SMTP_USER:
            return await NotificationService._send_email(user.email, subject, body)
        else:
            logger.info(f"[EMAIL MOCK] To: {user.email}\nSubject: {subject}\n{body}")
            return True

    @staticmethod
    def _build_confirmation_email(user: User, booking: Booking, table: Table) -> str:
        """Формирует текст письма с подтверждением."""
        return f"""
Здравствуйте, {user.full_name}!

Ваше бронирование успешно создано!

━━━━━━━━━━━━━━━━━━━━━
Номер бронирования: #{booking.id}
Дата и время: {booking.booking_date.strftime('%d.%m.%Y в %H:%M')}
Продолжительность: {booking.duration_minutes} минут
Столик №{table.number} (мест: {table.seats})
Количество гостей: {booking.guests_count}
Статус: Ожидает подтверждения
━━━━━━━━━━━━━━━━━━━━━

{'Ваши пожелания: ' + booking.special_requests if booking.special_requests else ''}

Мы свяжемся с вами для подтверждения.

С уважением,
Команда Restaurant Booking
        """.strip()

    @staticmethod
    async def _send_email(to_email: str, subject: str, body: str) -> bool:
        """Реальная отправка через SMTP."""
        try:
            import aiosmtplib
            from email.mime.text import MIMEText

            message = MIMEText(body, "plain", "utf-8")
            message["From"] = settings.SMTP_USER
            message["To"] = to_email
            message["Subject"] = subject

            await aiosmtplib.send(
                message,
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USER,
                password=settings.SMTP_PASSWORD,
                start_tls=True,
            )
            return True
        except Exception as e:
            logger.error(f"Ошибка отправки email: {e}")
            return False
