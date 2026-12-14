
from datetime import date

from flask_sqlalchemy import SQLAlchemy

# Initialize SQLAlchemy
db = SQLAlchemy()

# User model: store user information
class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)

    # Connect users to their strategies and trades
    strategies = db.relationship(
        "Strategy",
        back_populates="user",
        cascade="all, delete-orphan"
    )

    trades = db.relationship(
        "Trade",
        back_populates="user",
        cascade="all, delete-orphan"
    )

# Strategy model: store trading strategies
class Strategy(db.Model):
    __tablename__ = "strategies"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)

    # Link each strategy to a user
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    user = db.relationship("User", back_populates="strategies")

    # Connect strategies to their associated trades
    trades = db.relationship(
        "Trade",
        back_populates="strategy"
    )

# Trade model: store completed trades
class Trade(db.Model):
    __tablename__ = "trades"

    id = db.Column(db.Integer, primary_key=True)

    ticker = db.Column(db.String(10), nullable=False)
    position_type = db.Column(db.String(10), nullable=False)

    entry_price = db.Column(db.Float, nullable=False)
    exit_price = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Integer, nullable=False)

    trade_date = db.Column(db.Date, nullable=False, default=date.today)

    notes = db.Column(db.Text)

    fees = db.Column(db.Float, nullable=False, default=0.0)

    # Link each trade to a user and optional strategy
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id"),
        nullable=False
    )

    strategy_id = db.Column(
        db.Integer,
        db.ForeignKey("strategies.id", ondelete="SET NULL"),
        nullable=True
    )

    user = db.relationship("User", back_populates="trades")

    strategy = db.relationship(
        "Strategy",
        back_populates="trades"
    )

    # Calculate net profit/loss for long and short trades
    @property
    def profit_loss(self):
        if self.position_type == "Long":
            gross_profit = (self.exit_price - self.entry_price) * self.quantity
        else:
            gross_profit = (self.entry_price - self.exit_price) * self.quantity

        return round(gross_profit - self.fees, 2)
