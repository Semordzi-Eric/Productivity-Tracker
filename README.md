# ⚡ Performance Tracker

A premium, all-in-one productivity and lifestyle dashboard built with **Streamlit**, designed to help you master your schedule, track your learning journey, optimize your trading, and maintain peak fitness.

![Dashboard Preview](https://raw.githubusercontent.com/Semordzi-Eric/Productivity-Tracker/main/assets/preview.png) *(Note: Add a real screenshot here later)*

## 🚀 Features

### 📅 Daily Planner
- Strategic 7–11 PM schedule planning.
- Task categorization and duration tracking.
- Real-time completion status updates.

### 📊 Data Analysis Tracker
- Log study sessions for data science and analytics tools.
- Track topics, duration, and difficulty levels.
- Visualize learning progress over time.

### 📈 Trading Journal
- Dedicated tracker for **XAUUSD** (Gold) trades.
- Log entry/exit points, lot sizes, strategies, and PnL.
- Automatic Risk/Reward (RR) ratio calculation.

### 🏋️ Fitness & Body Metrics
- Comprehensive workout logging (Skipping, Dumbbells, Pushups, Jogging).
- Track body metrics like weight and waist circumference.
- Intensity scoring and calorie tracking.

### 🏠 Integrated Dashboard & Reports
- Unified KPI dashboard showing weekly progress.
- PDF report generation for weekly and monthly insights.
- Quick-log interface for rapid data entry.

## 🛠️ Tech Stack

- **Frontend/App:** [Streamlit](https://streamlit.io/)
- **Data Processing:** [Pandas](https://pandas.pydata.org/), [NumPy](https://numpy.org/)
- **Visualizations:** [Plotly](https://plotly.com/)
- **Database:** SQLite (Local persistence)
- **Report Generation:** [fpdf2](https://github.com/fpdf2/fpdf2)

## ⚙️ Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Semordzi-Eric/Productivity-Tracker.git
   cd Productivity-Tracker
   ```

2. **Create a virtual environment (Optional but recommended):**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

## 🏃 Usage

Launch the application using Streamlit:

```bash
streamlit run app.py
```

The app will be available in your browser at `http://localhost:8501`.

## 📁 Project Structure

- `app.py`: Main entry point and navigation hub.
- `pages/`: Individual modules for Dashboard, Planner, Trackers, etc.
- `database/`: SQLite schema and CRUD operations.
- `utils/`: Helper functions for UI components and PDF generation.
- `tracker.db`: Local database file (generated on first run).

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
