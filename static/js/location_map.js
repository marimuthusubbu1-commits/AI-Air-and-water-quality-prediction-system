/**
 * Leaflet.js Interactive World Map Module
 * AI Based Air and Water Quality Prediction System
 * Uses standard OpenStreetMap tiles (No CARTO API key required)
 */

let globalLeafletMapInstance = null;

/**
 * Initializes a single-location map centered on the specified coordinates.
 */
function initLocationMap(containerId, lat, lon, zoom = 11, info = {}) {
  const container = document.getElementById(containerId);
  if (!container) return null;

  // Clean up existing map instance on re-render
  if (globalLeafletMapInstance) {
    try {
      globalLeafletMapInstance.remove();
    } catch (e) {
      console.warn("Could not destroy prior map instance:", e);
    }
    globalLeafletMapInstance = null;
  }

  // Create Leaflet map instance centered on selected location
  const map = L.map(containerId, {
    center: [lat, lon],
    zoom: zoom,
    zoomControl: true,
    attributionControl: true
  });

  // Base tile layer: Standard OpenStreetMap Tiles (free, open, no API key required)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors'
  }).addTo(map);

  // Custom High-Visibility Glowing SVG Marker Icon
  const customPinHtml = `
    <div style="position: relative; width: 38px; height: 38px; display: flex; align-items: center; justify-content: center;">
      <div style="position: absolute; width: 36px; height: 36px; border-radius: 50%; background: rgba(74, 222, 128, 0.4); animation: leaflet-pulse 2s infinite ease-out;"></div>
      <div style="width: 24px; height: 24px; border-radius: 50%; background: #10b981; border: 3px solid #ffffff; box-shadow: 0 0 16px rgba(16,185,129,0.95); display: flex; align-items: center; justify-content: center; color: #ffffff; font-size: 11px;">
        <i class="fa-solid fa-location-dot" style="font-size: 12px; color: #ffffff;"></i>
      </div>
    </div>
  `;

  const customIcon = L.divIcon({
    html: customPinHtml,
    className: 'custom-leaflet-marker',
    iconSize: [38, 38],
    iconAnchor: [19, 19],
    popupAnchor: [0, -19]
  });

  // Place marker on selected location
  const marker = L.marker([lat, lon], { icon: customIcon }).addTo(map);

  // Popup Content using Dark-Theme Palette
  const cityName = info.city || 'Monitored Location';
  const countryName = info.country || 'Global Site';
  const flagEmoji = info.flag || '🌍';
  const aqiVal = info.aqi !== undefined ? info.aqi : '--';
  const wqiVal = info.wqi !== undefined ? info.wqi : '--';

  const popupHtml = `
    <div style="font-family: 'Inter', system-ui, sans-serif; min-width: 220px; color: #FFFFFF; padding: 4px;">
      <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px; border-bottom: 1px solid rgba(255,255,255,0.18); padding-bottom: 6px;">
        <span style="font-size: 20px;">${flagEmoji}</span>
        <div>
          <strong style="font-size: 15px; color: #FACC15; display: block; line-height: 1.2;">${cityName}</strong>
          <span style="font-size: 12px; color: #AFC0D0;">${countryName}</span>
        </div>
      </div>
      <div style="font-size: 12px; color: #D9E2EC; margin-bottom: 10px;">
        <i class="fa-solid fa-crosshairs" style="color: #4ADE80; margin-right: 5px;"></i>
        <span style="color: #FACC15; font-weight: 600;">${Number(lat).toFixed(4)}&deg; N, ${Number(lon).toFixed(4)}&deg; E</span>
      </div>
      <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 4px;">
        <div style="background: rgba(16,185,129,0.16); border: 1px solid rgba(74,222,128,0.45); border-radius: 8px; padding: 6px 8px; text-align: center;">
          <span style="font-size: 10px; color: #AFC0D0; display: block; font-weight: 600;">AIR (AQI)</span>
          <strong style="font-size: 15px; color: #4ADE80;">${aqiVal}</strong>
        </div>
        <div style="background: rgba(14,165,233,0.16); border: 1px solid rgba(56,189,248,0.45); border-radius: 8px; padding: 6px 8px; text-align: center;">
          <span style="font-size: 10px; color: #AFC0D0; display: block; font-weight: 600;">WATER (WQI)</span>
          <strong style="font-size: 15px; color: #38BDF8;">${wqiVal}</strong>
        </div>
      </div>
    </div>
  `;

  marker.bindPopup(popupHtml, {
    className: 'custom-leaflet-popup'
  }).openPopup();

  const bounds = [[lat, lon]];

  // Place optional verified monitoring station marker
  if (info.station && info.station.lat && info.station.lon) {
    const sLat = Number(info.station.lat);
    const sLon = Number(info.station.lon);
    bounds.push([sLat, sLon]);

    const stationPinHtml = `
      <div style="position: relative; width: 34px; height: 34px; display: flex; align-items: center; justify-content: center;">
        <div style="position: absolute; width: 32px; height: 32px; border-radius: 50%; background: rgba(56, 189, 248, 0.4); animation: leaflet-pulse 2.2s infinite ease-out;"></div>
        <div style="width: 22px; height: 22px; border-radius: 50%; background: #0284c7; border: 2.5px solid #ffffff; box-shadow: 0 0 14px rgba(56,189,248,0.9); display: flex; align-items: center; justify-content: center; color: #ffffff; font-size: 10px;">
          <i class="fa-solid fa-droplet" style="font-size: 11px; color: #ffffff;"></i>
        </div>
      </div>
    `;

    const stationIcon = L.divIcon({
      html: stationPinHtml,
      className: 'custom-station-marker',
      iconSize: [34, 34],
      iconAnchor: [17, 17],
      popupAnchor: [0, -17]
    });

    const stationMarker = L.marker([sLat, sLon], { icon: stationIcon }).addTo(map);

    const stationPopupHtml = `
      <div style="font-family: 'Inter', system-ui, sans-serif; min-width: 230px; color: #FFFFFF; padding: 4px;">
        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 6px; border-bottom: 1px solid rgba(255,255,255,0.18); padding-bottom: 5px;">
          <i class="fa-solid fa-building-columns text-info" style="font-size: 16px;"></i>
          <div>
            <strong style="font-size: 13px; color: #38BDF8; display: block; line-height: 1.2;">${info.station.name}</strong>
            <span style="font-size: 11px; color: #AFC0D0;">${info.station.agency}</span>
          </div>
        </div>
        <div style="font-size: 11px; color: #D9E2EC; margin-bottom: 6px;">
          <i class="fa-solid fa-water" style="color: #38BDF8; margin-right: 5px;"></i>
          <span>${info.station.water_body}</span>
        </div>
        <div style="font-size: 11px; color: #FACC15; margin-bottom: 4px;">
          <i class="fa-solid fa-ruler me-1"></i> Station Distance: <strong>${info.station.distance_km} km</strong>
        </div>
        <div style="font-size: 10px; color: #AFC0D0;">
          <i class="fa-solid fa-crosshairs me-1"></i> ${sLat.toFixed(4)}&deg; N, ${sLon.toFixed(4)}&deg; E
        </div>
      </div>
    `;

    stationMarker.bindPopup(stationPopupHtml, { className: 'custom-leaflet-popup' });
  }

  // Ensure map is properly sized and smoothly flies to the selected location or fits bounds
  setTimeout(() => {
    map.invalidateSize();
    if (bounds.length > 1) {
      map.fitBounds(bounds, { padding: [50, 50], maxZoom: 13 });
    } else {
      map.setView([lat, lon], zoom);
    }
  }, 150);

  globalLeafletMapInstance = map;
  return map;
}

/**
 * Initializes an interactive multi-location world map showing all monitored sites.
 */
function initMultiLocationWorldMap(containerId, locations) {
  const container = document.getElementById(containerId);
  if (!container || !locations || !locations.length) return null;

  if (globalLeafletMapInstance) {
    try {
      globalLeafletMapInstance.remove();
    } catch (e) {
      console.warn("Could not destroy prior map instance:", e);
    }
    globalLeafletMapInstance = null;
  }

  const map = L.map(containerId, {
    center: [20, 20],
    zoom: 2,
    zoomControl: true,
    attributionControl: true
  });

  // Base tile layer: Standard OpenStreetMap Tiles (free, open, no API key required)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap</a> contributors'
  }).addTo(map);

  const bounds = [];

  locations.forEach(loc => {
    if (!loc.latitude || !loc.longitude) return;

    bounds.push([loc.latitude, loc.longitude]);

    const pinHtml = `
      <div style="width: 22px; height: 22px; border-radius: 50%; background: #0ea5e9; border: 2px solid #ffffff; box-shadow: 0 0 12px rgba(14,165,233,0.9); display: flex; align-items: center; justify-content: center; color: #ffffff; font-size: 10px; cursor: pointer;">
        <i class="fa-solid fa-location-dot" style="color: #ffffff;"></i>
      </div>
    `;

    const icon = L.divIcon({
      html: pinHtml,
      className: 'multi-leaflet-marker',
      iconSize: [22, 22],
      iconAnchor: [11, 11],
      popupAnchor: [0, -11]
    });

    const marker = L.marker([loc.latitude, loc.longitude], { icon: icon }).addTo(map);

    const popupHtml = `
      <div style="font-family: 'Inter', system-ui, sans-serif; color: #FFFFFF; min-width: 190px; padding: 4px;">
        <strong style="font-size: 15px; color: #FACC15; display: block; margin-bottom: 2px;">${loc.location}</strong>
        <span style="font-size: 12px; color: #AFC0D0; display: block; margin-bottom: 8px;">${loc.country || ''}</span>
        <div style="font-size: 11px; color: #D9E2EC; margin-bottom: 10px;">
          <i class="fa-solid fa-crosshairs" style="color: #4ADE80; margin-right: 4px;"></i>
          <span style="color: #FACC15; font-weight: 600;">${Number(loc.latitude).toFixed(4)}&deg;, ${Number(loc.longitude).toFixed(4)}&deg;</span>
        </div>
        <a href="/location-analysis?city=${encodeURIComponent(loc.location)}" 
           style="display: block; background: #10b981; color: #FFFFFF; text-align: center; text-decoration: none; padding: 6px 12px; border-radius: 6px; font-size: 12px; font-weight: 600; box-shadow: 0 2px 8px rgba(16,185,129,0.4);">
          <i class="fa-solid fa-bolt me-1"></i> Analyze Location
        </a>
      </div>
    `;

    marker.bindPopup(popupHtml, { className: 'custom-leaflet-popup' });
  });

  if (bounds.length > 0) {
    map.fitBounds(bounds, { padding: [40, 40], maxZoom: 8 });
  }

  setTimeout(() => map.invalidateSize(), 150);

  globalLeafletMapInstance = map;
  return map;
}

// Add CSS animation and dark-theme popup styles
(function appendPulseStyles() {
  if (!document.getElementById('leafletPulseStyle')) {
    const style = document.createElement('style');
    style.id = 'leafletPulseStyle';
    style.innerHTML = `
      @keyframes leaflet-pulse {
        0% { transform: scale(0.6); opacity: 0.9; }
        70% { transform: scale(1.6); opacity: 0; }
        100% { transform: scale(1.8); opacity: 0; }
      }
      .custom-leaflet-popup .leaflet-popup-content-wrapper {
        background: rgba(11, 19, 32, 0.96) !important;
        border: 1px solid rgba(255, 255, 255, 0.18) !important;
        backdrop-filter: blur(14px) !important;
        border-radius: 12px !important;
        box-shadow: 0 12px 30px rgba(0,0,0,0.6) !important;
        color: #FFFFFF !important;
      }
      .custom-leaflet-popup .leaflet-popup-content {
        color: #FFFFFF !important;
        margin: 12px 14px !important;
      }
      .custom-leaflet-popup .leaflet-popup-tip {
        background: rgba(11, 19, 32, 0.96) !important;
      }
      .custom-leaflet-popup a.leaflet-popup-close-button {
        color: #AFC0D0 !important;
        padding: 8px 10px 0 0 !important;
      }
      .custom-leaflet-popup a.leaflet-popup-close-button:hover {
        color: #FFFFFF !important;
      }
      .leaflet-control-zoom a {
        background-color: rgba(16, 28, 46, 0.95) !important;
        color: #FFFFFF !important;
        border-color: rgba(255, 255, 255, 0.15) !important;
      }
      .leaflet-control-zoom a:hover {
        background-color: #1a2a44 !important;
        color: #FACC15 !important;
      }
      .leaflet-control-attribution {
        background: rgba(11, 19, 32, 0.88) !important;
        color: #AFC0D0 !important;
        font-size: 11px !important;
        border-radius: 4px !important;
        padding: 2px 8px !important;
        border: 1px solid rgba(255, 255, 255, 0.1) !important;
      }
      .leaflet-control-attribution a {
        color: #38BDF8 !important;
        text-decoration: none !important;
      }
      .leaflet-control-attribution a:hover {
        text-decoration: underline !important;
      }
    `;
    document.head.appendChild(style);
  }
})();
