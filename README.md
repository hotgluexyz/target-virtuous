# target-virtuous

A Singer target for [Virtuous](https://virtuoussoftware.com/), a donor management and fundraising platform. This target allows you to load data from Singer taps into Virtuous CRM.

## Features

This target supports the following data streams:

### Contacts
- **Create and update contacts** in Virtuous CRM
- **Contact information mapping** including:
  - Basic contact details (name, email, phone, website)
  - Contact type and description
  - Birth date information
  - Address management (multiple addresses per contact)
  - Custom fields support
- **Tag management** - automatically adds tags to contacts
- **Contact methods** - handles phone number and email subscriptions

### Deals
- **Create and update deals/gifts** in Virtuous
- **Deal information mapping** including:
  - Gift amount and date
  - Gift type classification
  - Contact association (by ID or email lookup)
- **Contact relationship** - automatically links deals to existing contacts

## Installation

Install from PyPI:

```bash
pip install target-virtuous
```

## Usage

### Basic Usage

Run the target directly with a Singer tap:

```bash
tap-your-source | target-virtuous --config config.json
```

## Config File

Create a `config.json` file:

```json
{
  "api_key": "your-virtuous-api-key"
}
```

### Command Line Options

```bash
# Show version
target-virtuous --version

# Show help
target-virtuous --help

# Show supported settings
target-virtuous --about
```

## API Endpoints

The target interacts with the following Virtuous API endpoints:

- `POST/PUT /Contact` - Contact creation and updates
- `GET /Contact/Find` - Contact lookup by email
- `POST/PUT /ContactAddress` - Address management
- `GET /ContactAddress/ByContact/{id}` - Retrieve contact addresses
- `POST /ContactTag` - Tag assignment
- `GET /ContactTag/ByContact/{id}` - Retrieve contact tags
- `GET /Tag` - Tag listing and management
- `POST/PUT /Gift` - Deal/gift creation and updates

## Development

### Setup Development Environment

```bash
# Install dependencies
pip install poetry
poetry install

# Run tests
poetry run pytest

# Run linting
poetry run ruff check .
```

### Testing

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=target_virtuous

# Test CLI
poetry run target-virtuous --help
```


