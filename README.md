# Medi-Check CH

iOS-App von Michael Wachter: Wechselwirkungs-Check, Medi-Index, Kategorien und Wechselwirkungs-Index für 186 in der Schweiz zugelassene Wirkstoffe, jede Wechselwirkung mit Quellen.

<img src="MediCheck/Assets.xcassets/AppIcon.appiconset/AppIcon.png" width="120" alt="App-Icon: grün-weisse Kapsel auf Blau">

## So entsteht die .ipa

Bei jedem Push auf `main` baut GitHub Actions die App auf einem macOS-Runner (Workflow `Build IPA`).
Die fertige `MediCheck.ipa` liegt danach unter **Releases** und im Lauf unter **Artifacts**.
Manuell starten: Tab **Actions → Build IPA → Run workflow**.

Die .ipa ist **unsigniert**. Zum Installieren auf dem iPhone signiert man sie mit der eigenen Apple-ID, z. B. mit **Sideloadly** oder **AltStore** (kostenlose Apple-ID: App läuft 7 Tage, dann neu signieren; mit Apple Developer Program: 1 Jahr).

## Lokal mit Xcode (Mac)

```bash
brew install xcodegen
xcodegen generate
open MediCheck.xcodeproj
```

In Xcode unter *Signing & Capabilities* dein Team wählen, iPhone anschliessen und auf ▶︎ drücken.

## Aufbau

- `MediCheck/index.html`: die komplette App (offline, keine Server nötig)
- `MediCheck/MediCheckApp.swift`: SwiftUI-Hülle mit WKWebView; externe Links öffnen in Safari
- `project.yml`: Projektdefinition für XcodeGen
- Der KI-Chat funktioniert nur in der claude.ai-Version und ist in der iOS-App ausgeblendet.

## Hinweis

Hilfsmittel, kein Ersatz für Fachinformation (swissmedicinfo.ch), ärztliche oder pharmazeutische Beratung. Kein Eintrag bedeutet nicht, dass keine Wechselwirkung besteht.
