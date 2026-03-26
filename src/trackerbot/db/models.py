from __future__ import annotations

from datetime import date, datetime, time

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, Integer, String, Text, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from trackerbot.db.base import Base, TimestampMixin
from trackerbot.enums import ActivityKind, CompletionStatus, Locale, TrackMode


class User(TimestampMixin, Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    telegram_id: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    locale: Mapped[Locale] = mapped_column(Enum(Locale, native_enum=False), nullable=False)
    timezone: Mapped[str] = mapped_column(String(128), nullable=False)

    activities: Mapped[list["Activity"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    achievements: Mapped[list["UserAchievement"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Activity(TimestampMixin, Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    kind: Mapped[ActivityKind] = mapped_column(Enum(ActivityKind, native_enum=False), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    track_mode: Mapped[TrackMode] = mapped_column(
        Enum(TrackMode, native_enum=False),
        default=TrackMode.BINARY,
        nullable=False,
    )
    value_count_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    target_value: Mapped[int | None] = mapped_column(Integer, nullable=True)

    user: Mapped[User] = relationship(back_populates="activities")
    schedules: Mapped[list["ActivitySchedule"]] = relationship(back_populates="activity", cascade="all, delete-orphan")
    reminders: Mapped[list["ActivityReminder"]] = relationship(back_populates="activity", cascade="all, delete-orphan")
    completions: Mapped[list["ActivityCompletion"]] = relationship(back_populates="activity", cascade="all, delete-orphan")


class ActivitySchedule(TimestampMixin, Base):
    __tablename__ = "activity_schedules"

    id: Mapped[int] = mapped_column(primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    weekdays_mask: Mapped[int] = mapped_column(Integer, nullable=False)
    active_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    active_to: Mapped[date | None] = mapped_column(Date, nullable=True)

    activity: Mapped[Activity] = relationship(back_populates="schedules")


class ActivityReminder(TimestampMixin, Base):
    __tablename__ = "activity_reminders"
    __table_args__ = (UniqueConstraint("activity_id", "reminder_time", name="uq_activity_reminder_time"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    reminder_time: Mapped[time] = mapped_column(Time, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    activity: Mapped[Activity] = relationship(back_populates="reminders")


class ActivityCompletion(TimestampMixin, Base):
    __tablename__ = "activity_completions"
    __table_args__ = (UniqueConstraint("activity_id", "completion_date", name="uq_activity_completion_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id", ondelete="CASCADE"), nullable=False, index=True)
    completion_date: Mapped[date] = mapped_column(Date, nullable=False)
    status: Mapped[CompletionStatus] = mapped_column(Enum(CompletionStatus, native_enum=False), nullable=False)
    value_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    activity: Mapped[Activity] = relationship(back_populates="completions")


class AchievementDefinition(Base):
    __tablename__ = "achievement_definitions"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(String(255), nullable=False)


class UserAchievement(TimestampMixin, Base):
    __tablename__ = "user_achievements"
    __table_args__ = (UniqueConstraint("user_id", "achievement_code", name="uq_user_achievement_code"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    achievement_code: Mapped[str] = mapped_column(String(64), ForeignKey("achievement_definitions.code"), nullable=False)
    unlocked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user: Mapped[User] = relationship(back_populates="achievements")
