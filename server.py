#!/usr/bin/env python3
"""
Home Assistant MCP Server

A Model Context Protocol server for Home Assistant integration.
Provides tools to interact with Home Assistant API including:
- Getting states of entities
- Calling services
- Managing automations
- Retrieving system info
"""

import asyncio
import json
import logging
import os
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urljoin

import aiohttp
from mcp.server import Server
from mcp.server.models import InitializationOptions
from mcp.server.lowlevel import NotificationOptions
from mcp.types import (
    Resource,
    Tool,
    TextContent,
    ImageContent,
    EmbeddedResource,
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("homeassistant-mcp")

class HomeAssistantClient:
    """Home Assistant API client"""
    
    def __init__(self, base_url: str, token: str):
        self.base_url = base_url.rstrip('/')
        self.token = token
        self.session: Optional[aiohttp.ClientSession] = None
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
    
    async def __aenter__(self):
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def _request(self, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Make HTTP request to Home Assistant API"""
        if not self.session:
            raise RuntimeError("Client not initialized. Use async context manager.")
        
        url = urljoin(self.base_url, endpoint)
        
        try:
            async with self.session.request(
                method, url, headers=self.headers, **kwargs
            ) as response:
                response.raise_for_status()
                return await response.json()
        except aiohttp.ClientError as e:
            logger.error(f"HTTP request failed: {e}")
            raise
        except Exception as e:
            logger.error(f"Request failed: {e}")
            raise
    
    async def get_states(self) -> List[Dict[str, Any]]:
        """Get all entity states"""
        return await self._request("GET", "/api/states")
    
    async def get_state(self, entity_id: str) -> Dict[str, Any]:
        """Get state of specific entity"""
        return await self._request("GET", f"/api/states/{entity_id}")
    
    async def call_service(self, domain: str, service: str, service_data: Optional[Dict] = None) -> List[Dict[str, Any]]:
        """Call a Home Assistant service"""
        endpoint = f"/api/services/{domain}/{service}"
        data = service_data or {}
        return await self._request("POST", endpoint, json=data)
    
    async def get_config(self) -> Dict[str, Any]:
        """Get Home Assistant configuration"""
        return await self._request("GET", "/api/config")
    
    async def get_services(self) -> List[Dict[str, Any]]:
        """Get all available services"""
        return await self._request("GET", "/api/services")
    
    async def get_events(self) -> List[Dict[str, Any]]:
        """Get event types"""
        return await self._request("GET", "/api/events")
    
    async def fire_event(self, event_type: str, event_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Fire an event"""
        endpoint = f"/api/events/{event_type}"
        data = event_data or {}
        return await self._request("POST", endpoint, json=data)
    
    async def get_history(self, start_time: Optional[str] = None, end_time: Optional[str] = None, 
                         filter_entity_id: Optional[str] = None, minimal_response: bool = False,
                         no_attributes: bool = False, significant_changes_only: bool = False) -> List[Dict[str, Any]]:
        """Get historical data"""
        if start_time:
            endpoint = f"/api/history/period/{start_time}"
        else:
            endpoint = "/api/history/period"
        
        params = {}
        if end_time:
            params["end_time"] = end_time
        if filter_entity_id:
            params["filter_entity_id"] = filter_entity_id
        if minimal_response:
            params["minimal_response"] = "true"
        if no_attributes:
            params["no_attributes"] = "true"
        if significant_changes_only:
            params["significant_changes_only"] = "true"
        
        return await self._request("GET", endpoint, params=params)
    
    async def get_logbook(self, start_time: Optional[str] = None, end_time: Optional[str] = None,
                         entity: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get logbook entries"""
        if start_time:
            endpoint = f"/api/logbook/{start_time}"
        else:
            endpoint = "/api/logbook"
        
        params = {}
        if end_time:
            params["end_time"] = end_time
        if entity:
            params["entity"] = entity
        
        return await self._request("GET", endpoint, params=params)
    
    async def get_error_log(self) -> str:
        """Get error log"""
        response = await self._request("GET", "/api/error_log")
        return response if isinstance(response, str) else str(response)
    
    async def get_calendars(self) -> List[Dict[str, Any]]:
        """Get list of calendar entities"""
        return await self._request("GET", "/api/calendars")
    
    async def get_calendar_events(self, calendar_id: str, start: str, end: str) -> List[Dict[str, Any]]:
        """Get calendar events for a specific calendar"""
        endpoint = f"/api/calendars/{calendar_id}"
        params = {"start": start, "end": end}
        return await self._request("GET", endpoint, params=params)
    
    async def get_camera_proxy(self, camera_entity_id: str) -> bytes:
        """Get camera image data"""
        endpoint = f"/api/camera_proxy/{camera_entity_id}"
        # This returns binary data, so we need special handling
        if not self.session:
            raise RuntimeError("Client not initialized. Use async context manager.")
        
        url = urljoin(self.base_url, endpoint)
        async with self.session.get(url, headers=self.headers) as response:
            response.raise_for_status()
            return await response.read()
    
    async def set_state(self, entity_id: str, state: str, attributes: Optional[Dict] = None) -> Dict[str, Any]:
        """Set or update entity state"""
        endpoint = f"/api/states/{entity_id}"
        data = {"state": state}
        if attributes:
            data["attributes"] = attributes
        return await self._request("POST", endpoint, json=data)
    
    async def delete_state(self, entity_id: str) -> Dict[str, Any]:
        """Delete entity state"""
        endpoint = f"/api/states/{entity_id}"
        return await self._request("DELETE", endpoint)
    
    async def render_template(self, template: str) -> str:
        """Render a Home Assistant template"""
        endpoint = "/api/template"
        data = {"template": template}
        result = await self._request("POST", endpoint, json=data)
        return result if isinstance(result, str) else str(result)
    
    async def check_config(self) -> Dict[str, Any]:
        """Check configuration validity"""
        return await self._request("POST", "/api/config/core/check_config")
    
    async def handle_intent(self, intent_name: str, intent_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Handle an intent"""
        endpoint = "/api/intent/handle"
        data = {"name": intent_name}
        if intent_data:
            data["data"] = intent_data
        return await self._request("POST", endpoint, json=data)
    
    async def call_service_with_response(self, domain: str, service: str, service_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Call service and get response data"""
        endpoint = f"/api/services/{domain}/{service}?return_response"
        data = service_data or {}
        return await self._request("POST", endpoint, json=data)

# Initialize MCP server
server = Server("homeassistant-mcp")

# Configuration
HA_URL = os.getenv("HA_URL", "http://homeassistant.local:8123")
HA_TOKEN = os.getenv("HA_TOKEN", "")

if not HA_TOKEN:
    logger.warning("HA_TOKEN not set. You'll need to provide it via environment variable.")

@server.list_resources()
async def handle_list_resources() -> List[Resource]:
    """List available Home Assistant resources"""
    return [
        Resource(
            uri="homeassistant://states",
            name="All Entity States",
            description="Current state of all Home Assistant entities",
            mimeType="application/json",
        ),
        Resource(
            uri="homeassistant://config",
            name="Home Assistant Configuration",
            description="Home Assistant system configuration",
            mimeType="application/json",
        ),
        Resource(
            uri="homeassistant://services",
            name="Available Services",
            description="List of all available Home Assistant services",
            mimeType="application/json",
        ),
        Resource(
            uri="homeassistant://events",
            name="Event Types",
            description="List of available event types",
            mimeType="application/json",
        ),
    ]

@server.read_resource()
async def handle_read_resource(uri: str) -> str:
    """Read Home Assistant resource data"""
    if not HA_TOKEN:
        return json.dumps({"error": "HA_TOKEN not configured"})
    
    try:
        async with HomeAssistantClient(HA_URL, HA_TOKEN) as client:
            if uri == "homeassistant://states":
                data = await client.get_states()
            elif uri == "homeassistant://config":
                data = await client.get_config()
            elif uri == "homeassistant://services":
                data = await client.get_services()
            elif uri == "homeassistant://events":
                data = await client.get_events()
            else:
                return json.dumps({"error": f"Unknown resource: {uri}"})
            
            return json.dumps(data, indent=2)
    
    except Exception as e:
        logger.error(f"Error reading resource {uri}: {e}")
        return json.dumps({"error": str(e)})

@server.list_tools()
async def handle_list_tools() -> List[Tool]:
    """List available Home Assistant tools"""
    return [
        Tool(
            name="get_entity_state",
            description="Get the current state of a Home Assistant entity",
            inputSchema={
                "type": "object",
                "properties": {
                    "entity_id": {
                        "type": "string",
                        "description": "Entity ID (e.g., light.living_room, sensor.temperature)"
                    }
                },
                "required": ["entity_id"]
            }
        ),
        Tool(
            name="call_service",
            description="Call a Home Assistant service",
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "description": "Service domain (e.g., light, switch, automation)"
                    },
                    "service": {
                        "type": "string",
                        "description": "Service name (e.g., turn_on, turn_off, toggle)"
                    },
                    "entity_id": {
                        "type": "string",
                        "description": "Target entity ID (optional)"
                    },
                    "service_data": {
                        "type": "object",
                        "description": "Additional service data (optional)"
                    }
                },
                "required": ["domain", "service"]
            }
        ),
        Tool(
            name="search_entities",
            description="Search for entities by name, domain, or state",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query (entity name, domain, or state)"
                    },
                    "domain": {
                        "type": "string",
                        "description": "Filter by domain (optional)"
                    },
                    "state": {
                        "type": "string",
                        "description": "Filter by state (optional)"
                    }
                },
                "required": ["query"]
            }
        ),
        Tool(
            name="get_area_entities",
            description="Get all entities in a specific area",
            inputSchema={
                "type": "object",
                "properties": {
                    "area_name": {
                        "type": "string",
                        "description": "Name of the area"
                    }
                },
                "required": ["area_name"]
            }
        ),
        Tool(
            name="fire_event",
            description="Fire a custom Home Assistant event",
            inputSchema={
                "type": "object",
                "properties": {
                    "event_type": {
                        "type": "string",
                        "description": "Type of event to fire"
                    },
                    "event_data": {
                        "type": "object",
                        "description": "Event data payload (optional)"
                    }
                },
                "required": ["event_type"]
            }
        ),
        Tool(
            name="get_history",
            description="Get historical data for entities with advanced filtering options",
            inputSchema={
                "type": "object",
                "properties": {
                    "entity_ids": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "List of entity IDs to get history for"
                    },
                    "start_time": {
                        "type": "string",
                        "description": "Start time (ISO format, optional)"
                    },
                    "end_time": {
                        "type": "string",
                        "description": "End time (ISO format, optional)"
                    },
                    "minimal_response": {
                        "type": "boolean",
                        "description": "Return minimal response for faster queries",
                        "default": False
                    },
                    "no_attributes": {
                        "type": "boolean",
                        "description": "Skip attributes in response for faster queries",
                        "default": False
                    },
                    "significant_changes_only": {
                        "type": "boolean",
                        "description": "Only return significant state changes",
                        "default": False
                    }
                },
                "required": ["entity_ids"]
            }
        ),
        Tool(
            name="get_logbook",
            description="Get logbook entries (event history)",
            inputSchema={
                "type": "object",
                "properties": {
                    "start_time": {
                        "type": "string",
                        "description": "Start time (ISO format, optional)"
                    },
                    "end_time": {
                        "type": "string",
                        "description": "End time (ISO format, optional)"
                    },
                    "entity": {
                        "type": "string",
                        "description": "Filter to specific entity (optional)"
                    }
                },
                "required": []
            }
        ),
        Tool(
            name="set_state",
            description="Set or update the state of an entity (does not control devices, use call_service for that)",
            inputSchema={
                "type": "object",
                "properties": {
                    "entity_id": {
                        "type": "string",
                        "description": "Entity ID to set state for"
                    },
                    "state": {
                        "type": "string",
                        "description": "New state value"
                    },
                    "attributes": {
                        "type": "object",
                        "description": "Entity attributes (optional)"
                    }
                },
                "required": ["entity_id", "state"]
            }
        ),
        Tool(
            name="delete_state",
            description="Delete an entity state",
            inputSchema={
                "type": "object",
                "properties": {
                    "entity_id": {
                        "type": "string",
                        "description": "Entity ID to delete"
                    }
                },
                "required": ["entity_id"]
            }
        ),
        Tool(
            name="render_template",
            description="Render a Home Assistant template",
            inputSchema={
                "type": "object",
                "properties": {
                    "template": {
                        "type": "string",
                        "description": "Template string to render (e.g., 'The temperature is {{ states(\"sensor.temperature\") }}')"
                    }
                },
                "required": ["template"]
            }
        ),
        Tool(
            name="check_config",
            description="Check Home Assistant configuration validity",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="get_error_log",
            description="Retrieve Home Assistant error log",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="get_calendars",
            description="Get list of calendar entities",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": []
            }
        ),
        Tool(
            name="get_calendar_events",
            description="Get events from a specific calendar",
            inputSchema={
                "type": "object",
                "properties": {
                    "calendar_id": {
                        "type": "string",
                        "description": "Calendar entity ID (e.g., calendar.personal)"
                    },
                    "start": {
                        "type": "string",
                        "description": "Start timestamp (ISO format)"
                    },
                    "end": {
                        "type": "string",
                        "description": "End timestamp (ISO format)"
                    }
                },
                "required": ["calendar_id", "start", "end"]
            }
        ),
        Tool(
            name="get_camera_image",
            description="Get image from a camera entity (returns base64 encoded image)",
            inputSchema={
                "type": "object",
                "properties": {
                    "camera_entity_id": {
                        "type": "string",
                        "description": "Camera entity ID (e.g., camera.front_door)"
                    }
                },
                "required": ["camera_entity_id"]
            }
        ),
        Tool(
            name="call_service_with_response",
            description="Call a service that returns response data (like weather forecasts)",
            inputSchema={
                "type": "object",
                "properties": {
                    "domain": {
                        "type": "string",
                        "description": "Service domain"
                    },
                    "service": {
                        "type": "string",
                        "description": "Service name"
                    },
                    "service_data": {
                        "type": "object",
                        "description": "Service data payload"
                    }
                },
                "required": ["domain", "service"]
            }
        ),
        Tool(
            name="handle_intent",
            description="Handle a Home Assistant intent",
            inputSchema={
                "type": "object",
                "properties": {
                    "intent_name": {
                        "type": "string",
                        "description": "Intent name (e.g., SetTimer, GetWeather)"
                    },
                    "intent_data": {
                        "type": "object",
                        "description": "Intent data (optional)"
                    }
                },
                "required": ["intent_name"]
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: Dict[str, Any]) -> List[TextContent]:
    """Handle tool calls"""
    if not HA_TOKEN:
        return [TextContent(
            type="text",
            text=json.dumps({"error": "HA_TOKEN not configured"})
        )]
    
    try:
        async with HomeAssistantClient(HA_URL, HA_TOKEN) as client:
            if name == "get_entity_state":
                entity_id = arguments["entity_id"]
                result = await client.get_state(entity_id)
                
            elif name == "call_service":
                domain = arguments["domain"]
                service = arguments["service"]
                service_data = arguments.get("service_data", {})
                
                # Add entity_id to service_data if provided
                if "entity_id" in arguments:
                    service_data["entity_id"] = arguments["entity_id"]
                
                result = await client.call_service(domain, service, service_data)
                
            elif name == "search_entities":
                all_states = await client.get_states()
                query = arguments["query"].lower()
                domain_filter = arguments.get("domain")
                state_filter = arguments.get("state")
                
                filtered_entities = []
                for entity in all_states:
                    # Check if query matches entity_id or friendly_name
                    matches_query = (
                        query in entity["entity_id"].lower() or
                        query in entity.get("attributes", {}).get("friendly_name", "").lower()
                    )
                    
                    # Apply domain filter
                    if domain_filter and not entity["entity_id"].startswith(f"{domain_filter}."):
                        continue
                    
                    # Apply state filter
                    if state_filter and entity["state"].lower() != state_filter.lower():
                        continue
                    
                    if matches_query:
                        filtered_entities.append(entity)
                
                result = filtered_entities
                
            elif name == "get_area_entities":
                # This would require additional API calls to get area information
                # For now, return a placeholder
                result = {"message": "Area entity lookup requires additional implementation"}
                
            elif name == "fire_event":
                event_type = arguments["event_type"]
                event_data = arguments.get("event_data")
                result = await client.fire_event(event_type, event_data)
                
            elif name == "get_history":
                entity_ids = arguments["entity_ids"]
                start_time = arguments.get("start_time")
                end_time = arguments.get("end_time")
                minimal_response = arguments.get("minimal_response", False)
                no_attributes = arguments.get("no_attributes", False)
                significant_changes_only = arguments.get("significant_changes_only", False)
                
                result = await client.get_history(
                    start_time=start_time,
                    end_time=end_time,
                    filter_entity_id=",".join(entity_ids),
                    minimal_response=minimal_response,
                    no_attributes=no_attributes,
                    significant_changes_only=significant_changes_only
                )
                
            elif name == "get_logbook":
                start_time = arguments.get("start_time")
                end_time = arguments.get("end_time")
                entity = arguments.get("entity")
                result = await client.get_logbook(start_time, end_time, entity)
                
            elif name == "set_state":
                entity_id = arguments["entity_id"]
                state = arguments["state"]
                attributes = arguments.get("attributes")
                result = await client.set_state(entity_id, state, attributes)
                
            elif name == "delete_state":
                entity_id = arguments["entity_id"]
                result = await client.delete_state(entity_id)
                
            elif name == "render_template":
                template = arguments["template"]
                result = await client.render_template(template)
                
            elif name == "check_config":
                result = await client.check_config()
                
            elif name == "get_error_log":
                result = await client.get_error_log()
                
            elif name == "get_calendars":
                result = await client.get_calendars()
                
            elif name == "get_calendar_events":
                calendar_id = arguments["calendar_id"]
                start = arguments["start"]
                end = arguments["end"]
                result = await client.get_calendar_events(calendar_id, start, end)
                
            elif name == "get_camera_image":
                import base64
                camera_entity_id = arguments["camera_entity_id"]
                image_data = await client.get_camera_proxy(camera_entity_id)
                result = {
                    "image_base64": base64.b64encode(image_data).decode('utf-8'),
                    "content_type": "image/jpeg"
                }
                
            elif name == "call_service_with_response":
                domain = arguments["domain"]
                service = arguments["service"]
                service_data = arguments.get("service_data", {})
                result = await client.call_service_with_response(domain, service, service_data)
                
            elif name == "handle_intent":
                intent_name = arguments["intent_name"]
                intent_data = arguments.get("intent_data")
                result = await client.handle_intent(intent_name, intent_data)
                
            else:
                result = {"error": f"Unknown tool: {name}"}
        
        return [TextContent(
            type="text", 
            text=json.dumps(result, indent=2)
        )]
    
    except Exception as e:
        logger.error(f"Error in tool {name}: {e}")
        return [TextContent(
            type="text",
            text=json.dumps({"error": str(e)})
        )]

async def main():
    """Run the MCP server"""
    # Import here to avoid issues if mcp package isn't available
    from mcp.server.stdio import stdio_server
    
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="homeassistant-mcp",
                server_version="1.0.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={},
                ),
            ),
        )

if __name__ == "__main__":
    asyncio.run(main())
