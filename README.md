# TradeTrack 
### Plan · Trade · Grow

TradeTrack is a web-based trading journal developed as my CSC 235 final project. It allows users to record completed trades, organize trading strategies, review trading performance, and look up stock market information.

## Features

- **Dashboard:** Displays trading statistics, overall profit/loss, win rate, best-performing strategy, recent trades, reflections, and a cumulative performance chart.
- **Trade Journal:** Allows users to record, edit, and delete completed trades.
- **Profit/Loss Calculations:** Automatically calculates profit or loss for long and short positions, including trading fees.
- **Strategy Management:** Allows users to create, edit, and delete trading strategies and associate them with trades.
- **Stock Lookup:** Searches for companies and displays company profiles and stock quote information using the Finnhub API.
- **Responsive Design:** Custom CSS provides a responsive layout for different screen sizes.

## Technologies Used

- Python
- Flask
- SQLite
- Flask-SQLAlchemy
- HTML5 and Jinja2
- CSS
- Bootstrap 5 (used for error alerts)
- JavaScript
- Chart.js
- Finnhub API

## Database Structure

The application uses three related database tables:

- **Users:** Stores user account information.
- **Strategies:** Stores trading strategies associated with users.
- **Trades:** Stores completed trades and their associated user and optional strategy.

The database uses primary keys and foreign keys to establish relationships between the tables.

## External API

TradeTrack integrates the Finnhub API to provide stock market information.

The application uses the following endpoints:

- Symbol Lookup: Searches for companies and stock symbols.
- Quote: Retrieves stock price and daily performance information.
- Company Profile 2: Retrieves company information such as industry, country, and exchange.

An API key is required. It is stored in a local `.env` file and is not included in the repository.

## Installation and Setup

1. Download or clone the project repository.
2. Open the project folder in VS Code.
3. Create a Python virtual environment:

   ```bash
   python -m venv venv
   ```

4. Activate the virtual environment on Windows:

   ```powershell
   .\venv\Scripts\Activate
   ```

5. Install the required packages:

   ```bash
   pip install -r requirements.txt
   ```

6. Create a `.env` file in the main project folder using `.env.example` as a reference.

7. Add your Finnhub API key to the `.env` file:

   ```dotenv
   FINNHUB_API_KEY=your_finnhub_api_key_here
   ```

8. Start the Flask application:

   ```bash
   python app.py
   ```

9. Open the local address displayed in the terminal in your web browser.

The application automatically creates the database tables and initializes a demonstration account if they do not already exist.

## Demonstration Account

TradeTrack currently uses a demonstration account for project purposes. User registration and login authentication were not implemented.

## Project Files

- `app.py` – Flask application, routes, API integration, and application logic.
- `models.py` – SQLAlchemy database models and relationships.
- `templates/` – HTML and Jinja templates.
- `static/css/style.css` – Custom website styling.
- `instance/tradetrack.db` – SQLite database containing the project data.
- `ERdiagram.png` – Entity Relationship Diagram.

## Video Walkthrough

Video link: [VIDEOSHARE](https://1drv.ms/v/c/c92b426176d87b2d/IQC_kuKva_RMRauAARQrYRYvAbLPXUqePdVDsSCep1VNCIs?e=WAyWEN)

