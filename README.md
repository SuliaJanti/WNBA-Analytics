
---

#  **WNBA Analytics Dashboard**  
An interactive Streamlit dashboard for exploring WNBA player performance, team locations, and advanced player comparisons.  
Built with Python, Streamlit, Plotly, Folium, and Pandas.

Top players by PTS, AST, REB, STL, BLK, FG%, 3P%, FT%.
- Interactive bar and pie charts.
- Dynamic filtering by team, position, and stat type.

### **Team Map**
- Folium map showing all WNBA team locations.
- Team‑colored markers.
- Clickable popups linking to team websites.

### **Player Comparison**
- Compare two players.
- Radar chart visualization.
- Normalized stat comparison.
- Side‑by‑side stat table.

### **Modern UI**
- Dark theme styling.
- Responsive layout.
- Clean section organization.

---

## **Installation**

### 1. Clone the repository
```bash
git clone https://github.com/SuliaJanti/WNBA-analytics.git
cd <your-repo-name>
```

### 2. Create a virtual environment
```bash
python -m venv .venv
```

### 3. Activate it
```bash
.\.venv\Scripts\activate
```

### 4. Install dependencies
```bash
pip install -r requirements.txt
```

---

## ▶️ **Run the App**

```bash
streamlit run app.py
```

Then open:

```
http://localhost:8501
```

---

## **Project Structure**

```
.
├── app.py                # Main Streamlit app
├── README.md             # Documentation
└── wnba-logo,png         # Logo Image
```

---

## **Requirements Stack**

- Python  
- Streamlit  
- Pandas  
- Plotly  
- Folium  
- Geopy  
- Webcolors  

---

## **License**

MIT License.

---

## **Links**

- WNBA Official Site: [https://www.wnba.com/](https://www.wnba.com/)

## **Credit Line**

This project was inspired by the WNBA Analytics Dashboard by elizabethsiegle.
