# Calm Space iOS OTA setting

Ye public repo sirf Calm Space iOS app ki OTA design/setting ke liye hai.

- Sirf `ios-ota` branch use hogi. `main` branch par push nahi karna hai.
- `ota/remote-config.json` badal kar `ios-ota` par push karne se GitHub Actions check karke GitHub Pages par live karega. Publish sirf isi public repo se hota hai; private code repo ka workflow sirf validation karta hai.
- Live URL: https://harsh24130.github.io/Calm-Space-iOS-OTA/remote-config.json
- Is repo me Swift code, password, secret key, backend key, admin email ya personal data kabhi mat rakho.
- Asal app code private repo `harsh24130/Calm-Space-iOS` me hai.

Galti ho jaye to galat commit revert karke `ios-ota` par push karo. Emergency me `ota/remote-config.json` me `"enabled": false` push karne se app built-in design par wapas chali jayegi.

Per-profile change ke liye `ota/remote-config.json` me `roleOverrides` use karo, jaise sirf student ka color/banner badalna ho to `"roleOverrides": { "student": { "theme": { "accent": "#E85D9E" } } }`. Ek profile ka override dusri profile (peer/expert/admin) par asar nahi dalta. Kill switch (`enabled`), force update aur polling/cache jaan-bujh kar global hain. Validator override par bhi wahi safety rules lagata hai (SOS/Settings hide, galat color/link, secret reject).
