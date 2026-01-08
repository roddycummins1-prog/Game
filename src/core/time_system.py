"""
Time System for the Medieval City Simulation.
Manages game time, seasons, and time-based events.
"""

from typing import Optional, List, Callable, Dict, Any
from dataclasses import dataclass, field
from enum import Enum, auto


class Season(Enum):
    """The four seasons of the year."""
    SPRING = "Spring"
    SUMMER = "Summer"
    AUTUMN = "Autumn"
    WINTER = "Winter"


class TimeOfDay(Enum):
    """General time of day periods."""
    DAWN = "Dawn"          # 5-7
    MORNING = "Morning"    # 7-12
    AFTERNOON = "Afternoon"  # 12-17
    EVENING = "Evening"    # 17-20
    NIGHT = "Night"        # 20-5


@dataclass
class GameTime:
    """
    Represents a point in game time.
    Uses a fantasy calendar with 12 months, 30 days each.
    """
    year: int = 1
    month: int = 1  # 1-12
    day: int = 1    # 1-30
    hour: int = 8   # 0-23
    minute: int = 0  # 0-59

    # Month names for the fantasy world
    MONTH_NAMES = [
        "Deepwinter", "Icemelt", "Seedsow", "Rainbloom",
        "Sunpeak", "Highsun", "Goldleaf", "Harvestmoon",
        "Leaffall", "Dimlight", "Frostfall", "Longnight"
    ]

    # Days per month
    DAYS_PER_MONTH = 30
    MONTHS_PER_YEAR = 12
    HOURS_PER_DAY = 24
    MINUTES_PER_HOUR = 60

    @property
    def month_name(self) -> str:
        """Get the name of the current month."""
        return self.MONTH_NAMES[self.month - 1]

    @property
    def season(self) -> Season:
        """Get the current season based on month."""
        if self.month in [3, 4, 5]:
            return Season.SPRING
        elif self.month in [6, 7, 8]:
            return Season.SUMMER
        elif self.month in [9, 10, 11]:
            return Season.AUTUMN
        else:
            return Season.WINTER

    @property
    def time_of_day(self) -> TimeOfDay:
        """Get the general time of day."""
        if 5 <= self.hour < 7:
            return TimeOfDay.DAWN
        elif 7 <= self.hour < 12:
            return TimeOfDay.MORNING
        elif 12 <= self.hour < 17:
            return TimeOfDay.AFTERNOON
        elif 17 <= self.hour < 20:
            return TimeOfDay.EVENING
        else:
            return TimeOfDay.NIGHT

    @property
    def is_daytime(self) -> bool:
        """Check if it's currently daytime."""
        return 6 <= self.hour < 20

    @property
    def day_of_year(self) -> int:
        """Get the day number within the year (1-360)."""
        return (self.month - 1) * self.DAYS_PER_MONTH + self.day

    @property
    def total_days(self) -> int:
        """Get total days since game start."""
        return (self.year - 1) * self.DAYS_PER_MONTH * self.MONTHS_PER_YEAR + self.day_of_year

    @property
    def total_hours(self) -> int:
        """Get total hours since game start."""
        return self.total_days * self.HOURS_PER_DAY + self.hour

    def copy(self) -> 'GameTime':
        """Create a copy of this GameTime."""
        return GameTime(self.year, self.month, self.day, self.hour, self.minute)

    def format_time(self) -> str:
        """Format time as HH:MM."""
        return f"{self.hour:02d}:{self.minute:02d}"

    def format_date(self) -> str:
        """Format date as 'Day X of MonthName, Year Y'."""
        return f"Day {self.day} of {self.month_name}, Year {self.year}"

    def format_full(self) -> str:
        """Format full date and time."""
        return f"{self.format_time()}, {self.format_date()}"

    def __str__(self) -> str:
        return self.format_full()

    def __repr__(self) -> str:
        return f"GameTime(Y{self.year}M{self.month}D{self.day} {self.hour:02d}:{self.minute:02d})"

    def to_dict(self) -> Dict[str, int]:
        """Serialize to dictionary."""
        return {
            'year': self.year,
            'month': self.month,
            'day': self.day,
            'hour': self.hour,
            'minute': self.minute
        }

    @classmethod
    def from_dict(cls, data: Dict[str, int]) -> 'GameTime':
        """Deserialize from dictionary."""
        return cls(**data)


class TimeSystem:
    """
    Manages the flow of game time and triggers time-based events.
    """

    def __init__(self, event_bus: 'EventBus'):
        self.current_time = GameTime()
        self.event_bus = event_bus
        self.time_scale = 1.0  # Multiplier for time passage
        self.paused = False
        self._last_season = self.current_time.season

    def advance_minutes(self, minutes: int) -> List[str]:
        """
        Advance time by the specified number of minutes.
        Returns list of time events that occurred.
        """
        if self.paused:
            return []

        events_triggered = []
        minutes = int(minutes * self.time_scale)

        for _ in range(minutes):
            self.current_time.minute += 1
            if self.current_time.minute >= GameTime.MINUTES_PER_HOUR:
                self.current_time.minute = 0
                events_triggered.extend(self._advance_hour())

        return events_triggered

    def advance_hours(self, hours: int) -> List[str]:
        """Advance time by the specified number of hours."""
        events = []
        for _ in range(hours):
            events.extend(self._advance_hour())
        return events

    def advance_days(self, days: int) -> List[str]:
        """Advance time by the specified number of days."""
        events = []
        for _ in range(days):
            # Advance to next day at same hour
            remaining_hours = GameTime.HOURS_PER_DAY - self.current_time.hour
            events.extend(self.advance_hours(remaining_hours))
        return events

    def _advance_hour(self) -> List[str]:
        """Advance by one hour and trigger appropriate events."""
        from .event import Event, EventTypes

        events_triggered = []
        old_time = self.current_time.copy()

        self.current_time.hour += 1
        events_triggered.append(EventTypes.HOUR_PASSED)
        self.event_bus.emit(Event(
            EventTypes.HOUR_PASSED,
            data={'old_time': old_time.to_dict(), 'new_time': self.current_time.to_dict()}
        ))

        if self.current_time.hour >= GameTime.HOURS_PER_DAY:
            self.current_time.hour = 0
            events_triggered.extend(self._advance_day())

        return events_triggered

    def _advance_day(self) -> List[str]:
        """Advance by one day and trigger appropriate events."""
        from .event import Event, EventTypes

        events_triggered = []
        old_time = self.current_time.copy()

        self.current_time.day += 1
        events_triggered.append(EventTypes.DAY_PASSED)
        self.event_bus.emit(Event(
            EventTypes.DAY_PASSED,
            data={'old_time': old_time.to_dict(), 'new_time': self.current_time.to_dict()}
        ))

        # Check for week passed (every 7 days)
        if self.current_time.day % 7 == 1:
            events_triggered.append(EventTypes.WEEK_PASSED)
            self.event_bus.emit(Event(
                EventTypes.WEEK_PASSED,
                data={'old_time': old_time.to_dict(), 'new_time': self.current_time.to_dict()}
            ))

        if self.current_time.day > GameTime.DAYS_PER_MONTH:
            self.current_time.day = 1
            events_triggered.extend(self._advance_month())

        return events_triggered

    def _advance_month(self) -> List[str]:
        """Advance by one month and trigger appropriate events."""
        from .event import Event, EventTypes

        events_triggered = []
        old_time = self.current_time.copy()
        old_season = self._last_season

        self.current_time.month += 1
        events_triggered.append(EventTypes.MONTH_PASSED)
        self.event_bus.emit(Event(
            EventTypes.MONTH_PASSED,
            data={'old_time': old_time.to_dict(), 'new_time': self.current_time.to_dict()}
        ))

        # Check for season change
        new_season = self.current_time.season
        if new_season != old_season:
            events_triggered.append(EventTypes.SEASON_CHANGED)
            self.event_bus.emit(Event(
                EventTypes.SEASON_CHANGED,
                data={
                    'old_season': old_season.value,
                    'new_season': new_season.value,
                    'time': self.current_time.to_dict()
                }
            ))
            self._last_season = new_season

        if self.current_time.month > GameTime.MONTHS_PER_YEAR:
            self.current_time.month = 1
            events_triggered.extend(self._advance_year())

        return events_triggered

    def _advance_year(self) -> List[str]:
        """Advance by one year and trigger appropriate events."""
        from .event import Event, EventTypes

        events_triggered = []
        old_year = self.current_time.year

        self.current_time.year += 1
        events_triggered.append(EventTypes.YEAR_PASSED)
        self.event_bus.emit(Event(
            EventTypes.YEAR_PASSED,
            data={'old_year': old_year, 'new_year': self.current_time.year}
        ))

        return events_triggered

    def set_time(self, game_time: GameTime) -> None:
        """Set the current game time directly."""
        self.current_time = game_time.copy()
        self._last_season = self.current_time.season

    def pause(self) -> None:
        """Pause time progression."""
        self.paused = True

    def resume(self) -> None:
        """Resume time progression."""
        self.paused = False

    def to_dict(self) -> Dict[str, Any]:
        """Serialize time system state."""
        return {
            'current_time': self.current_time.to_dict(),
            'time_scale': self.time_scale,
            'paused': self.paused
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any], event_bus: 'EventBus') -> 'TimeSystem':
        """Deserialize time system state."""
        system = cls(event_bus)
        system.current_time = GameTime.from_dict(data['current_time'])
        system.time_scale = data.get('time_scale', 1.0)
        system.paused = data.get('paused', False)
        system._last_season = system.current_time.season
        return system
