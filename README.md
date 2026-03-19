# Saudi LinkedIn Autonomous Intelligence System

An autonomous B2B lead discovery and engagement system targeting Saudi Arabia's mega-project infrastructure market.

## Overview

This system autonomously discovers, scores, and engages with high-value B2B leads in the Saudi Arabian infrastructure market. It targets decision-makers involved in:

- **NEOM** - The $500B smart city project
- **Qiddiya** - Entertainment & sports city
- **Red Sea Project** - Luxury tourism development
- **Saudi Aramco** - Oil & gas infrastructure
- And other Vision 2030 mega-projects

## Features

### 🔍 Intelligent Lead Discovery
- Search LinkedIn for professionals in target sectors
- Filter by industry, location, and connection degree
- Focus on 1st, 2nd, and 3rd degree connections

### 📊 Lead Scoring Engine
- **Strategic Elite (85+)**: Immediate priority engagement
- **High Value (70-84)**: Standard engagement pipeline
- **Observe (<70)**: Monitor for opportunities

### 📈 Sector Priority System
- **Tier S**: Predictive Maintenance AI, Industrial Automation, Operational Systems
- **Tier A**: Digital Twins, BIM Platforms, Sovereign Ledger AI (SLAI)
- **Tier B**: Financial Infrastructure

### 🤖 Automated Engagement
- Connection requests with personalized messages
- Direct messaging for warm leads
- Post engagement (likes, comments)
- Rate-limited to avoid account restrictions

### 💾 Data Persistence
- JSON-based local storage
- Lead history tracking
- Engagement logging
- Statistics dashboard

## Directory Structure

```
saudi-linkedin-bot/
├── config.py              # Configuration & credentials
├── linkedin_client.py    # LinkedIn API wrapper (simulated)
├── lead_scoring.py       # Lead scoring engine
├── sector_priorities.py   # Sector tier definitions
├── messaging.py          # Adaptive messaging system
├── engagement.py         # Engagement decision engine
├── data_store.py         # JSON-based data storage
├── main.py               # Main orchestration script
├── .env                  # Environment variables (create from template)
├── data/                 # Data storage directory
│   ├── leads.json
│   ├── engagement_log.json
│   └── messages.json
└── README.md
```

## Quick Start

### 1. Installation

```bash
# Clone or navigate to the project directory
cd saudi-linkedin-bot

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install python-dotenv
```

### 2. Configuration

Copy the `.env` template and configure:

```bash
cp .env.example .env  # or copy .env template
```

Edit `.env` with your credentials:

```env
LINKEDIN_EMAIL=your_email@example.com
LINKEDIN_PASSWORD=your_password
GITHUB_TOKEN=your_github_token
LOG_LEVEL=INFO
SIMULATION_MODE=true
```

### 3. Run the Bot

```bash
# Full cycle (discover + process + engage)
python main.py --mode full

# Discover new leads only
python main.py --mode discover

# Process existing leads
python main.py --mode process

# Engage with posts
python main.py --mode posts

# Check status
python main.py --mode status
```

## Usage Examples

### Discover Leads in Predictive Maintenance

```python
from main import SaudiLinkedInBot

bot = SaudiLinkedInBot(use_simulation=True)

# Search for leads in specific sector
leads = bot.search_and_discover_leads(
    keywords=["predictive maintenance", "industrial automation"],
    industries=["Technology", "Manufacturing"],
    locations=["Saudi Arabia", "UAE"],
    limit=10
)

# Process and engage
results = bot.process_existing_leads(limit=15)

bot.close()
```

### Get Lead Statistics

```python
from data_store import get_datastore

store = get_datastore()
stats = store.get_statistics()

print(f"Total leads: {stats['total_leads']}")
print(f"Strategic Elite: {stats['leads_by_tier']['strategic_elite']}")
print(f"High Value: {stats['leads_by_tier']['high_value']}")
print(f"Connected: {stats['connection_status']['connected']}")
```

## Engagement Limits

The system enforces rate limits to avoid LinkedIn restrictions:

| Action | Limit |
|--------|-------|
| Connections per run | 15 |
| Messages per run | 8 |
| Likes per day | 3 |
| Comments per 3 days | 1 |

## Sector Priorities

### Tier S (Highest Priority)
- Predictive Maintenance AI
- Industrial & Logistics Automation
- Operational Systems (HVAC, Security, etc.)
- Construction Technology

### Tier A (High Priority)
- Digital Twins & BIM Platforms
- Sovereign Ledger AI (SLAI)
- Smart City & IoT
- Cybersecurity

### Tier B (Standard Priority)
- Financial Infrastructure
- Real Estate Development
- Hospitality & Tourism
- Healthcare Infrastructure

## Production Use

### LinkedIn API Integration

The current implementation uses simulation mode. For production:

1. **MCP Integration**: Set up a LinkedIn MCP server
2. Update `linkedin_client.py` to use real API
3. Configure rate limiting appropriately

### Scheduling

To run automatically, add to crontab (Linux/Mac):

```bash
# Run every day at 9 AM
0 9 * * * cd /path/to/saudi-linkedin-bot && python main.py --mode full
```

Or use Windows Task Scheduler for Windows.

## Troubleshooting

### Simulation Mode
If you see "Simulated authentication successful", the bot is running in simulation mode. Set `SIMULATION_MODE=false` in `.env` for real LinkedIn operations.

### Rate Limiting
If engagements fail, check the limits status. The system will automatically skip actions when limits are reached.

### Data Issues
Check the `data/` directory for JSON files. You can export leads using:

```python
from data_store import get_datastore
store = get_datastore()
store.export_leads("exports/leads.csv", format="csv")
```

## License

MIT License - Use at your own risk. LinkedIn's Terms of Service may prohibit automated scraping.

## Disclaimer

This tool is for educational purposes. Automated LinkedIn activities may violate LinkedIn's Terms of Service. Use responsibly and at your own risk.
