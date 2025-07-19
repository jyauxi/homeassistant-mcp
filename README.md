# Home Assistant MCP Server

A Model Context Protocol (MCP) server for integrating with Home Assistant. This server provides tools and resources to interact with your Home Assistant instance via the REST API.

## Features

### 🔧 **Core Operations**
- **Entity State Management**: Get, set, update, and delete entity states
- **Service Calls**: Execute Home Assistant services with full response support
- **Entity Search**: Advanced search with filtering by name, domain, or state
- **Event Handling**: Fire custom events with data payloads

### 📊 **Data & History**
- **Historical Data**: Advanced history queries with filtering options
- **Logbook Access**: Get event history and entity changes
- **Error Logs**: Retrieve Home Assistant error logs for debugging
- **Template Rendering**: Render Home Assistant templates with live data

### 📅 **Calendar & Media**
- **Calendar Integration**: List calendars and get events
- **Camera Support**: Get images from camera entities (base64 encoded)
- **Configuration Management**: Check config validity and get system info

### 🤖 **Advanced Features**
- **Intent Handling**: Process Home Assistant intents
- **Area Management**: Get entities by area (expandable)
- **Service Response Data**: Call services that return data (like weather)
- **Complete REST API Coverage**: All documented endpoints supported

## Installation

1. Clone this repository:
```bash
git clone https://github.com/YOUR_USERNAME/homeassistant-mcp.git
cd homeassistant-mcp
```

2. Run the setup script:
```bash
./setup.sh
```

3. Get your Home Assistant Long-Lived Access Token:
   - Log into your Home Assistant web interface
   - Go to Profile (click on your user name in bottom left)
   - Scroll down to "Long-lived access tokens"
   - Click "Create Token"
   - Give it a name (e.g., "MCP Server")
   - Copy the token

4. Configure your settings:
```bash
cp .env.example .env
# Edit .env with your Home Assistant URL and token
```

5. Test the connection:
```bash
python test_connection.py
```

## Usage with MCP Clients

### Warp Terminal Integration

1. Run the setup script:
```bash
./setup.sh
```

2. Configure Warp to use the MCP server:
```bash
warp mcp add-server --config mcp_config.json
```

Or manually start the server:
```bash
./start_server.sh
```

### Claude Desktop Configuration

Add to your Claude Desktop config file (`~/Library/Application Support/Claude/claude_desktop_config.json` on macOS):

```json
{
  "mcpServers": {
    "homeassistant": {
      "command": "/path/to/homeassistant-mcp/start_server.sh",
      "env": {},
      "args": []
    }
  }
}
```

## Available Tools

### `get_entity_state`
Get the current state of a specific Home Assistant entity.
```json
{
  "entity_id": "light.living_room"
}
```

### `call_service`
Call a Home Assistant service to control devices.
```json
{
  "domain": "light",
  "service": "turn_on",
  "entity_id": "light.living_room",
  "service_data": {
    "brightness": 255,
    "color_temp": 3000
  }
}
```

### `search_entities`
Search for entities by name, domain, or state.
```json
{
  "query": "temperature",
  "domain": "sensor"
}
```

### `fire_event`
Fire a custom event in Home Assistant.
```json
{
  "event_type": "custom_automation_trigger",
  "event_data": {
    "source": "mcp_server",
    "action": "test"
  }
}
```

### `get_history`
Get historical data for specific entities.
```json
{
  "entity_ids": ["sensor.temperature", "light.living_room"],
  "start_time": "2024-01-01T00:00:00Z"
}
```

## Available Resources

- `homeassistant://states` - Current state of all entities
- `homeassistant://config` - Home Assistant configuration
- `homeassistant://services` - Available services
- `homeassistant://events` - Available event types

## Usage Examples

### Turn on a light
```json
{
  "tool": "call_service",
  "arguments": {
    "domain": "light",
    "service": "turn_on",
    "entity_id": "light.living_room"
  }
}
```

### Check temperature sensors
```json
{
  "tool": "search_entities",
  "arguments": {
    "query": "temperature",
    "domain": "sensor"
  }
}
```

### Get current state of all lights
```json
{
  "tool": "search_entities",
  "arguments": {
    "query": "light",
    "domain": "light"
  }
}
```

## Security

- Store your Home Assistant token securely
- Use environment variables for configuration
- Consider network security between your MCP client and Home Assistant
- Limit token permissions if possible

## Troubleshooting

### Connection Issues
- Verify Home Assistant URL is accessible
- Check if Home Assistant API is enabled
- Ensure token is valid and has proper permissions

### Authentication Errors
- Regenerate long-lived access token
- Check token format (should be a long string)
- Verify token is set in environment variable

### Service Call Failures
- Check entity IDs exist in Home Assistant
- Verify service names and parameters
- Check Home Assistant logs for errors

## Contributing

Feel free to submit issues and enhancement requests!
