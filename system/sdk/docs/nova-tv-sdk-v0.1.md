# Nova TV SDK 0.1
## Architecture Specification

Project: Nova TV OS
Status: Initial development specification
Target hardware: Khadas Edge-V Pro / RK3399 ARM64
Initial resolution: 1920x1080

## 1. Architecture

Nova TV SDK provides common services to applications running on Nova TV OS.

Applications must remain independent of each other and use documented SDK interfaces.

Initial application:
- Paramount+ Private Lab

Planned private applications:
- RaiPlay Private Lab
- Mediaset Infinity Private Lab
- Pluto TV Private Lab
- Prime Video Private Lab

## 2. Nova TV UI SDK

Responsibilities:
- TV-oriented user interfaces
- Remote control navigation
- Focus management
- Horizontal and vertical navigation
- Application menus
- Content carousels
- Dialogs and settings screens

Initial API:
- nova.ui.setFocus(elementId)
- nova.ui.getFocusedElement()
- nova.ui.navigate(direction)
- nova.ui.showDialog(options)
- nova.ui.closeDialog()

Supported navigation:
- up
- down
- left
- right
- enter
- back
- home

## 3. Nova App SDK

Responsibilities:
- Application lifecycle
- Application identification
- Launch and exit
- Application settings
- Notifications
- Application permissions

Initial API:
- nova.app.getInfo()
- nova.app.exit()
- nova.app.getSettings()
- nova.app.setSettings(settings)

## 4. Nova Account API

Responsibilities:
- Secure account sessions
- Authentication integration
- Session status
- Logout
- Secure credential storage where authorized

Initial API:
- nova.account.getSession(provider)
- nova.account.saveSession(provider, session)
- nova.account.clearSession(provider)
- nova.account.isAuthenticated(provider)

Provider credentials must never be stored in plain text.

## 5. Nova Media SDK

Responsibilities:
- Video playback
- Audio playback
- HLS and MPEG-DASH integration
- Playback controls
- Audio track selection
- Subtitle selection
- Playback position
- Hardware decoder integration

Initial API:
- nova.media.open(source, options)
- nova.media.play()
- nova.media.pause()
- nova.media.stop()
- nova.media.seek(position)
- nova.media.getStatus()
- nova.media.getAudioTracks()
- nova.media.selectAudioTrack(id)
- nova.media.getSubtitles()
- nova.media.selectSubtitle(id)

Actual format and DRM support depends on hardware, drivers, codecs and authorized DRM integration.

## 6. Nova DRM API

Responsibilities:
- Integration with authorized DRM systems
- Secure license acquisition
- DRM capability reporting
- Playback security requirements

Initial API:
- nova.drm.getCapabilities()
- nova.drm.createSession(provider, configuration)
- nova.drm.closeSession(sessionId)

Nova must not redistribute proprietary DRM components or bypass provider authorization.

## 7. Nova Content Discovery SDK

Responsibilities:
- Home screen recommendations
- New releases
- Content metadata
- Continue watching
- Favorites
- Provider attribution
- Deep links into installed applications

Initial API:
- nova.discovery.registerProvider(provider)
- nova.discovery.getSections()
- nova.discovery.getRecommendations(provider)
- nova.discovery.getContinueWatching()
- nova.discovery.updateProgress(item)
- nova.discovery.openContent(provider, contentId)

Only content metadata and integrations authorized by each provider may be used.

## 8. Application integration

Each application will implement provider-specific adapters.

Provider adapters must not access another application's private data.

The Nova Home will consume normalized content metadata through Content Discovery.

## 9. Security

- Applications must have unique identifiers.
- Applications must declare permissions.
- Credentials and tokens must be protected.
- Packages must be signed and verified.
- Provider DRM components must remain under their respective licenses.
- Private Lab applications must not be published in the official repository.

## 10. Development phases

Phase 1: SDK interface specification.
Phase 2: UI SDK prototype.
Phase 3: Remote control integration.
Phase 4: App lifecycle integration.
Phase 5: Content Discovery prototype.
Phase 6: Account integration.
Phase 7: Media SDK prototype.
Phase 8: Authorized DRM integration.
Phase 9: Paramount+ Private Lab.
Phase 10: Additional private applications.

## 11. Compatibility

Initial target:
- ARM64
- Khadas Edge-V Pro
- RK3399
- Debian development environment
- 1080p TV interface

The SDK must be designed so that its application interfaces can later be implemented on the dedicated Nova TV OS image.
