from __future__ import annotations

import json
import logging
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any

import requests


class CurrencyConverter(ABC):
    """Базовый конвертер USD -> целевая валюта."""

    @property
    @abstractmethod
    def target_currency(self) -> str:
        """Код валюты назначения"""

    @abstractmethod
    def convert(self, amount_usd: float) -> float:
        """Конвертирует сумму в USD в целевую валюту."""


class BaseUsdConverter(CurrencyConverter):

    API_URL = "https://api.exchangerate-api.com/v4/latest/USD"
    TARGET_CURRENCY = ""

    def __init__(
        self,
        *,
        timeout: int = 10,
        max_retries: int = 3,
        retry_delay: int = 2,
        cache_file: str | None = None,
        cache_expiry: int = 3600,
    ) -> None:
        self.timeout = timeout
        self.max_retries = max_retries
        self.retry_delay = retry_delay
        self.cache_expiry = cache_expiry
        self.cache_file = Path(cache_file) if cache_file else None
        self.logger = logging.getLogger(self.__class__.__name__)
        self.rates = self._get_rates()

    @property
    def target_currency(self) -> str:
        return self.TARGET_CURRENCY

    def convert(self, amount_usd: float) -> float:
        rate = self.rates.get(self.target_currency)
        if rate is None:
            raise ValueError(f"Валюта {self.target_currency} не найдена в курсах.")
        return amount_usd * rate

    def _get_rates(self) -> dict[str, float]:
        cached_rates = self._load_from_cache()
        if cached_rates is not None:
            return cached_rates

        for attempt in range(1, self.max_retries + 1):
            try:
                response = requests.get(self.API_URL, timeout=self.timeout)
                response.raise_for_status()
                rates = response.json()["rates"]
                self._save_to_cache(rates)
                return rates
            except (requests.RequestException, json.JSONDecodeError, KeyError) as exc:
                self.logger.warning(
                    "Не удалось получить курсы (попытка %s/%s): %s",
                    attempt,
                    self.max_retries,
                    exc,
                )
                if attempt < self.max_retries:
                    time.sleep(self.retry_delay)

        raise RuntimeError("Не удалось получить курсы валют после всех попыток.")

    def _load_from_cache(self) -> dict[str, float] | None:
        if not self.cache_file or not self.cache_file.exists():
            return None

        try:
            with self.cache_file.open("r", encoding="utf-8") as file:
                data: dict[str, Any] = json.load(file)
            timestamp = data["timestamp"]
            rates = data["rates"]
            if time.time() - timestamp <= self.cache_expiry:
                return rates
        except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
            self.logger.warning("Не удалось прочитать кэш курсов: %s", exc)

        return None

    def _save_to_cache(self, rates: dict[str, float]) -> None:
        if not self.cache_file:
            return

        try:
            payload = {"timestamp": time.time(), "rates": rates}
            with self.cache_file.open("w", encoding="utf-8") as file:
                json.dump(payload, file)
        except OSError as exc:
            self.logger.warning("Не удалось сохранить кэш курсов: %s", exc)