from datetime import date
import json
import os
import time
import math

from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

from dotenv import load_dotenv
from flask import Flask, render_template, request, redirect, url_for

from models import db, User, Strategy, Trade


# Load environment variables, including the Finnhub API key
load_dotenv()

app = Flask(__name__)

# Cache Finnhub responses for 1 minute to reduce API requests
API_CACHE = {}
API_CACHE_DURATION = 60

# Configure the SQLite database
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///tradetrack.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Connect SQLAlchemy to Flask
db.init_app(app)


# Request Finnhub data, using cached results when available
def finnhub_request(endpoint, parameters, api_key):
    cache_key = (
        endpoint,
        tuple(sorted(parameters.items()))
    )

    cached_entry = API_CACHE.get(cache_key)

    # Return cached data if it is less than 1 minutes old
    if (
        cached_entry
        and time.monotonic() - cached_entry["timestamp"]
        < API_CACHE_DURATION
    ):
        return cached_entry["data"]

    # Build the API request with the key from the environment
    request_parameters = {
        **parameters,
        "token": api_key
    }

    url = (
        "https://finnhub.io/api/v1/"
        + endpoint
        + "?"
        + urlencode(request_parameters)
    )

    # Retrieve and decode the JSON response
    with urlopen(url, timeout=10) as response:
        data = json.loads(
            response.read().decode("utf-8")
        )

    # Save the response temporarily for future requests
    API_CACHE[cache_key] = {
        "timestamp": time.monotonic(),
        "data": data
    }

    return data



# Dashboard: display trading statistics and performance
@app.route("/")
def home():
    demo_user = User.query.filter_by(username="demo").first()

    # Retrieve the user's trades and strategies
    trades = Trade.query.filter_by(
        user_id=demo_user.id
    ).order_by(
        Trade.trade_date.desc(),
        Trade.id.desc()
    ).all()

    strategies = Strategy.query.filter_by(
        user_id=demo_user.id
    ).all()

    # Calculate overall profit/loss and win rate
    total_profit_loss = round(
        sum(trade.profit_loss for trade in trades), 2
    )

    winning_trades = sum(
        1 for trade in trades if trade.profit_loss > 0
    )

    if trades:
        win_rate = round(
            (winning_trades / len(trades)) * 100, 1
        )
    else:
        win_rate = None
    
    # Calculate losing trades and average profit/loss
    losing_trades = sum(
        1 for trade in trades if trade.profit_loss < 0
    )

    if trades:
        average_profit_loss = round(
            total_profit_loss / len(trades), 2
        )
    else:
        average_profit_loss = 0
    
    # Find the best-performing strategy
    strategy_results = []

    for strategy in strategies:
        associated_trades = strategy.trades

        if associated_trades:
            strategy_total = round(
                sum(trade.profit_loss for trade in associated_trades), 2
            )

            strategy_results.append(
                (strategy.name, strategy_total)
            )

    if strategy_results:
        best_strategy_name, best_strategy_profit = max(
            strategy_results, key=lambda item: item[1]
        )
    else:
        best_strategy_name = "No data"
        best_strategy_profit = 0

    # Retrieve recent trades and reflections
    recent_trades = trades[:3]

    reflection_trades = [
        trade for trade in trades
        if trade.notes and trade.notes.strip()
    ][:3]

    # Get trades in chronological order for the chart
    performance_trades = Trade.query.filter_by(
        user_id=demo_user.id
    ).order_by(
        Trade.trade_date.asc(),
        Trade.id.asc()
    ).all()

    # Calculate cumulative profit/loss for the chart
    chart_labels = ["Starting Point"]
    chart_values = [0]
    cumulative_profit = 0

    for trade in performance_trades:
        cumulative_profit += trade.profit_loss

        chart_labels.append(
            f"{trade.trade_date.strftime('%b %d')} · {trade.ticker}"
        )

        chart_values.append(round(cumulative_profit, 2))

    # Pass dashboard data to the HTML template
    return render_template(
        "dashboard.html",
        total_profit_loss=total_profit_loss,
        trade_count=len(trades),
        win_rate=win_rate,
        strategy_count=len(strategies),
        recent_trades=recent_trades,
        chart_labels=chart_labels,
        chart_values=chart_values,
        winning_trades=winning_trades,
        losing_trades=losing_trades,
        average_profit_loss=average_profit_loss,
        best_strategy_name=best_strategy_name,
        best_strategy_profit=best_strategy_profit,
        reflection_trades=reflection_trades
    )


# Strategies: display and create strategies
@app.route("/strategies", methods=["GET", "POST"])
def strategies():
    demo_user = User.query.filter_by(username="demo").first()

    error = None

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name:
            error = "Please enter a strategy name."

        elif len(name) > 100:
            error = "Strategy name cannot exceed 100 characters."

        else:
            existing = Strategy.query.filter(
                Strategy.user_id == demo_user.id,
                db.func.lower(Strategy.name) == name.lower()
            ).first()

            if existing:
                error = "This strategy already exists."

            else:
                new_strategy = Strategy(
                    name=name,
                    description=description,
                    user_id=demo_user.id
                )

                db.session.add(new_strategy)
                db.session.commit()

                return redirect(url_for("strategies"))

    all_strategies = Strategy.query.filter_by(
        user_id=demo_user.id
    ).order_by(Strategy.name).all()

    return render_template(
        "strategies.html",
        strategies=all_strategies,
        error=error
    )


# Delete a strategy while preserving its trades
@app.route("/strategies/delete/<int:strategy_id>", methods=["POST"])
def delete_strategy(strategy_id):
    demo_user = User.query.filter_by(username="demo").first()

    strategy = Strategy.query.filter_by(
        id=strategy_id,
        user_id=demo_user.id
    ).first_or_404()
 
    for trade in strategy.trades:
        trade.strategy = None

    db.session.delete(strategy)
    db.session.commit()

    return redirect(url_for("strategies"))

# Edit an existing strategy
@app.route("/strategies/edit/<int:strategy_id>", methods=["GET", "POST"])
def edit_strategy(strategy_id):
    demo_user = User.query.filter_by(username="demo").first()

    strategy = Strategy.query.filter_by(
        id=strategy_id,
        user_id=demo_user.id
    ).first_or_404()

    error = None

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name:
            error = "Please enter a strategy name."

        elif len(name) > 100:
            error = "Strategy name cannot exceed 100 characters."

        else:
            existing = Strategy.query.filter(
                Strategy.user_id == demo_user.id,
                db.func.lower(Strategy.name) == name.lower(),
                Strategy.id != strategy.id
            ).first()

            if existing:
                error = "A strategy with this name already exists."
            else:
                strategy.name = name
                strategy.description = description

                db.session.commit()
                return redirect(url_for("strategies"))

    return render_template(
        "edit_strategy.html",
        strategy=strategy,
        error=error
    )


# Edit an existing trade
@app.route("/journal/edit/<int:trade_id>", methods=["GET", "POST"])
def edit_trade(trade_id):
    demo_user = User.query.filter_by(username="demo").first()

    trade = Trade.query.filter_by(
        id=trade_id,
        user_id=demo_user.id
    ).first_or_404()

    strategies = Strategy.query.filter_by(
        user_id=demo_user.id
    ).order_by(Strategy.name).all()

    error = None

    if request.method == "POST":
        ticker = request.form.get("ticker", "").strip().upper()
        position_type = request.form.get("position_type")
        entry_price = request.form.get("entry_price", "")
        exit_price = request.form.get("exit_price", "")
        quantity = request.form.get("quantity", "")
        trade_date = request.form.get("trade_date", "")
        fees = request.form.get("fees", "0")
        notes = request.form.get("notes", "").strip()
        strategy_id = request.form.get("strategy_id")

        try:
            entry_price = float(entry_price)
            exit_price = float(exit_price)
            quantity = int(quantity)
            fees = float(fees)

         
            if not all(math.isfinite(value) for value in (
                entry_price,
                exit_price,
                fees
            )):
                raise ValueError()

            if not ticker or len(ticker) > 10:
                raise ValueError()


            if position_type not in ["Long", "Short"]:
                raise ValueError()

            if entry_price <= 0 or exit_price <= 0:
                raise ValueError()

            if quantity <= 0 or fees < 0:
                raise ValueError()

            if trade_date:
                trade_date = date.fromisoformat(trade_date)
            else:
                raise ValueError()

            selected_strategy = None

            if strategy_id:
                selected_strategy = Strategy.query.filter_by(
                    id=int(strategy_id),
                    user_id=demo_user.id
                ).first()

                if selected_strategy is None:
                    raise ValueError()

            # Update the existing trade
            trade.ticker = ticker
            trade.position_type = position_type
            trade.entry_price = entry_price
            trade.exit_price = exit_price
            trade.quantity = quantity
            trade.trade_date = trade_date
            trade.fees = fees
            trade.notes = notes
            trade.strategy = selected_strategy

            db.session.commit()

            return redirect(url_for("journal"))

        except (ValueError, TypeError):
            db.session.rollback()
            error = "Please check your entries. Make sure all values are valid."

    return render_template(
        "edit_trade.html",
        trade=trade,
        strategies=strategies,
        error=error
    )


# Delete a trade
@app.route("/journal/delete/<int:trade_id>", methods=["POST"])
def delete_trade(trade_id):
    demo_user = User.query.filter_by(username="demo").first()

    trade = Trade.query.filter_by(
        id=trade_id,
        user_id=demo_user.id
    ).first_or_404()

    db.session.delete(trade)
    db.session.commit()

    return redirect(url_for("journal"))


# Journal: record trades and display trading history
@app.route("/journal", methods=["GET", "POST"])
def journal():
    demo_user = User.query.filter_by(username="demo").first()

    strategies = Strategy.query.filter_by(
        user_id=demo_user.id
    ).order_by(Strategy.name).all()

    error = None

    if request.method == "POST":
        ticker = request.form.get("ticker", "").strip().upper()
        position_type = request.form.get("position_type")
        entry_price = request.form.get("entry_price", "")
        exit_price = request.form.get("exit_price", "")
        quantity = request.form.get("quantity", "")
        trade_date = request.form.get("trade_date", "")
        fees = request.form.get("fees", "0")
        notes = request.form.get("notes", "").strip()
        strategy_id = request.form.get("strategy_id")

        try:

            entry_price = float(entry_price)
            exit_price = float(exit_price)
            quantity = int(quantity)
            fees = float(fees)

            if not all(math.isfinite(value) for value in (
                entry_price,
                exit_price,
                fees
            )):
                raise ValueError("Prices and fees must be valid numbers.")

            if not ticker or len(ticker) > 10:
                raise ValueError("Enter a valid stock ticker.")


            if position_type not in ["Long", "Short"]:
                raise ValueError("Select Long or Short.")

            if entry_price <= 0 or exit_price <= 0:
                raise ValueError("Prices must be greater than zero.")

            if quantity <= 0:
                raise ValueError("Quantity must be greater than zero.")

            if fees < 0:
                raise ValueError("Fees cannot be negative.")

            if trade_date:
                trade_date = date.fromisoformat(trade_date)
            else:
                trade_date = date.today()

            selected_strategy = None

            if strategy_id:
                selected_strategy = Strategy.query.filter_by(
                    id=int(strategy_id),
                    user_id=demo_user.id
                ).first()

                if selected_strategy is None:
                    raise ValueError("Please select a valid strategy.")

            new_trade = Trade(
                ticker=ticker,
                position_type=position_type,
                entry_price=entry_price,
                exit_price=exit_price,
                quantity=quantity,
                trade_date=trade_date,
                fees=fees,
                notes=notes,
                user_id=demo_user.id,
                strategy=selected_strategy
            )

            db.session.add(new_trade)
            db.session.commit()

            return redirect(url_for("journal"))

        except (ValueError, TypeError):
            db.session.rollback()
            error = "Please check your entries. Prices, quantity, date, and strategy must be valid."

    
    # Get all trades for journal statistics
    all_trades = Trade.query.filter_by(
        user_id=demo_user.id
    ).all()

    total_profit_loss = round(
        sum(trade.profit_loss for trade in all_trades), 2
    )

    # Display five trades per page, newest first
    page = request.args.get("page", 1, type=int)
    page = max(page, 1)

    pagination = Trade.query.filter_by(
        user_id=demo_user.id
    ).order_by(
        Trade.trade_date.desc(),
        Trade.id.desc()
    ).paginate(
        page=page,
        per_page=5,
        error_out=False
    )

    trades = pagination.items


    return render_template(
        "journal.html",
        trades=trades,
        strategies=strategies,
        error=error,
        total_profit_loss=total_profit_loss,
        today=date.today().isoformat(),
        pagination=pagination
    )


# Stock Lookup: search companies and retrieve Finnhub data
@app.route("/stock-lookup", methods=["GET", "POST"])
def stock_lookup():
    error = None
    search_results = []
    profile_data = None
    quote_data = None
    ticker = ""
    search_query = ""

    api_key = os.getenv("FINNHUB_API_KEY")

    if request.method == "POST":

        action = request.form.get("action", "search")

        if not api_key:
            error = "The stock lookup service is not configured."

        else:
            try:

                if action == "search":

                    search_query = request.form.get(
                        "company", ""
                    ).strip()

                    if not search_query or len(search_query) > 50:
                        error = "Please enter a valid company name or ticker."

                    else:
                        search_data = finnhub_request(
                            "search",
                            {"q": search_query},
                            api_key
                        )

                        search_results = search_data.get(
                            "result", []
                        )

                        if not search_results:
                            error = "No matching companies were found."


                elif action == "select":

                    ticker = request.form.get(
                        "ticker", ""
                    ).strip().upper()

                    if (
                        not ticker
                        or len(ticker) > 10
                        or not ticker.replace(".", "").replace("-", "").isalnum()
                    ):
                        error = "Please select a valid stock ticker."

                    else:
                        profile_data = finnhub_request(
                            "stock/profile2",
                            {"symbol": ticker},
                            api_key
                        )

                        quote = finnhub_request(
                            "quote",
                            {"symbol": ticker},
                            api_key
                        )

                        if not profile_data:
                            error = (
                                "Company information is unavailable "
                                "for this ticker."
                            )

                        if not quote or quote.get("c") is None:
                            error = (
                                f"Quote information is unavailable for {ticker}."
                            )

                        else:
                            quote_data = {
                                "current": quote.get("c"),
                                "change": quote.get("d"),
                                "percent_change": quote.get("dp"),
                                "high": quote.get("h"),
                                "low": quote.get("l"),
                                "open": quote.get("o"),
                                "previous_close": quote.get("pc")
                            }
                else:
                    error = "Invalid stock lookup action."           

            except HTTPError as e:
                if e.code == 429:
                    error = (
                        "Finnhub rate limit reached. "
                        "Please try again later."
                    )
                else:
                    error = "Finnhub could not complete the request."

            except (URLError, TimeoutError):
                error = "Could not connect to Finnhub. Please try again."

            except (ValueError, KeyError, TypeError):
                error = "Finnhub returned an unexpected response."

    return render_template(
        "stock_lookup.html",
        ticker=ticker,
        search_query=search_query,
        search_results=search_results,
        profile_data=profile_data,
        quote_data=quote_data,
        error=error
    )


# Initialize database tables and demo records
with app.app_context():
    db.create_all()

    demo_user = User.query.filter_by(username="demo").first()

    if demo_user is None:
        demo_user = User(
            username="demo",
            email="demo@tradetrack.local"
        )
        db.session.add(demo_user)
        db.session.commit()

    # Create an initial strategy
    demo_strategy = Strategy.query.filter_by(
        name="Swing Trading",
        user_id=demo_user.id
    ).first()

    if demo_strategy is None:
        demo_strategy = Strategy(
            name="Swing Trading",
            description="Holding positions for several days or weeks.",
            user_id=demo_user.id
        )
        db.session.add(demo_strategy)
        db.session.commit()

# Start the Flask development server
if __name__ == "__main__":
    app.run(debug=True)
