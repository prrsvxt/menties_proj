import asyncio
import time
import logging
import random

from src.exceptions.circuit_breaker import CircuitOpenError


logger = logging.getLogger(__name__)


class CircuitBreaker:
    def __init__(
            self, 
            error_threshold: int = 5,
            open_timeout: int = 30,
    ):
        self.error_threshold = error_threshold
        self.open_timeout  = open_timeout
        self.max_attempts = 3

        self.state = 'closed'
        self.failure_count = 0
        self.opened_at = None
        self.probe_in_progress = False
        self.base_delay = 5
        

        self.lock = asyncio.Lock()


    async def call(self, operation):
        is_probe = False

        async with self.lock:
            if self.state == 'open':
                if self.opened_at + self.open_timeout < time.monotonic():
                    self.state = 'half-open'
                    logger.info('Circuit breaker changed state: open -> half-open')
                else:
                    logger.warning('Circuit breaker is open; request blocked')
                    raise CircuitOpenError('Circuit breaker is open')
                
            if self.state == 'half-open':
                if self.probe_in_progress:
                    logger.warning('Circuit breaker probe is already running; request blocked')
                    raise CircuitOpenError('Circuit breaker is open')

                self.probe_in_progress = True
                is_probe = True

        if is_probe:
            try:
                result = await operation()
            except Exception:
                async with self.lock:
                    self.state = 'open'
                    self.opened_at = time.monotonic()
                    self.probe_in_progress = False
                    logger.warning('Circuit breaker probe failed; state changed: half-open -> open', exc_info=True)
                raise

            async with self.lock:
                self.state = 'closed'
                self.opened_at = None
                self.failure_count = 0
                self.probe_in_progress = False
                logger.info('Circuit breaker probe succeeded; state changed: half-open -> closed')

            return result

        attempt = 0

        while attempt < self.max_attempts:
            try:
                result = await operation()
                return result
            except Exception:
                attempt += 1
                self.failure_count += 1
                logger.warning(f'Circuit breaker request failed; failure count: {self.failure_count}')

                if self.failure_count >= self.error_threshold:
                    self.state = 'open'
                    self.opened_at = time.monotonic()
                    logger.error('Circuit breaker changed state: closed -> open')
                    raise

                if attempt == self.max_attempts:
                    raise

                delay = self.base_delay * 2 ** (attempt - 1)
                delay = random.uniform(0, delay)
                await asyncio.sleep(delay)
