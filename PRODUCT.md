# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Static HTML/CSS/JS with Three.js ES Modules inside `nha-san-3d/`, runnable directly via static HTTP server without a build step.

## Users

- Primary users: Architecture enthusiasts, cultural explorers, students, and web visitors discovering traditional Vietnamese stilt house architecture (Nhà Sàn vùng cao & nông thôn Việt Nam) on desktop and mobile browsers.
- Situation: Exploring an interactive 3D architectural visualization directly in the browser, switching between panoramic inspection and immersive first-person walking.

## Product Purpose

Deliver a serene, culturally authentic, interactive 3D web experience of a traditional Vietnamese stilt house set in a lush tropical garden. Success means smooth real-time PBR rendering, responsive controls (OrbitControls and First-Person exploration), tactile cultural object interactions, and effortless atmospheric switching between tropical daylight and warm lantern-lit night.

## Positioning

Combines authentic highland and rural Vietnamese architectural craft (switchable thick palm-leaf thatch and traditional terracotta clay-tile roofs, natural timber columns, elevated woven bamboo flooring, wooden staircase, ventilated veranda with rolled bamboo blinds, woven jute hammock, and shaded wooden plank bed *phản gỗ*) with interactive cultural storytelling and real-time PBR tropical lighting.

## Operating Context

- Browser-based 3D viewport occupying the full screen with a refined, unobtrusive floating HUD.
- Supports desktop (mouse OrbitControls, WASD + PointerLock First-Person walking, click-to-interact) and responsive touch/mobile viewports.

## Capabilities and Constraints

- Switchable roof architecture: Thick palm-leaf thatch (*Mái lá cọ*) and traditional terracotta clay tiles (*Mái ngói đất nung*).
- Surroundings: Serene lotus pond (*Ao sen*) with water reflections, tall areca palms (*Hàng cau*), banana trees (*Cây chuối*), dense bamboo groves (*Bụi tre*), and ancient red brick / stepping-stone pathways.
- Cultural details underneath the stilt house: Traditional jute hammock (*Võng đay*) with gentle swing physics/interaction and shaded wooden platform (*Phản gỗ*).
- Interactive objects: Clickable hammock, bamboo blinds (roll up/down), silk lanterns & rustic oil lamps (toggle warm glow), lotus pond/cultural hotspots displaying concise cultural notes.
- Lighting & Graphics: Procedural PBR textures (bark, woven bamboo, palm thatch, terracotta tiles, aged brick, rippling water), dynamic tropical sun & sky dome, soft PCF shadows, hemisphere/ambient occlusion feel, ACES Filmic tone mapping, and Day/Night transition.
- Camera system: Smooth OrbitControls, preset architectural camera angles (Toàn cảnh, Sân vườn & Ao sen, Gầm nhà sàn, Hiên nhà), and First-Person walk mode with collision/height clamping (including walking up the wooden staircase onto the bamboo floor!).
- UI language: Vietnamese.

