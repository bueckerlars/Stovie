# iOS Shortcut "Zu Stovie"

Safari on iPhone and iPad cannot share to a web app, so a Shortcut sends links and photos to Stovie. You build it once in the Shortcuts app; it takes about ten minutes. Action names are given as in English iOS, with the German name in brackets.

The Shortcut sends to `POST /api/v1/imports` with a personal API token that may only create imports (scope `imports:create`). The import then shows up in Stovie under **Neues Rezept → Offene Importe**, where you check and save it. Photos need an AI model that reads images; links work without one if the page has structured recipe data.

## 1. Create the token

In Stovie open **Haushalt & Konto**, section **Vom Handy und Browser importieren**, and tap **Token erstellen** (name "iPhone", valid for 1 year). Copy the **server address** and the **token**: the token is shown only once. You can revoke it under **MCP-Zugriff**, where it is listed as "Import vom Handy".

Your server must be reachable from the phone over HTTPS (see [installation.md](installation.md)).

## 2. Build the Shortcut

Open **Shortcuts**, tap **+**, name the Shortcut **Zu Stovie**. In its details (the **ⓘ** button) turn on **Show in Share Sheet** (Im Share-Sheet anzeigen) and limit the accepted types to **URLs**, **Safari web pages** and **Images**.

Add these actions in order:

1. **Text** (Text): your server address, e.g. `https://stovie.example.com` (no slash at the end).
2. **Set Variable** (Variable festlegen): name `Server`, input: the Text above.
3. **Text**: `Bearer ` followed by your token, e.g. `Bearer stv_…` (one space after `Bearer`).
4. **Set Variable**: name `Auth`.
5. **Get URLs from Input** (URLs aus Eingabe abrufen), input: **Shortcut Input** (Kurzbefehleingabe).
6. **If** (Wenn): **URLs** **has any value** (hat einen beliebigen Wert).
7. Inside the If: **Get Item from List** (Objekt aus Liste abrufen): **First Item** of **URLs**.
8. Inside the If: **Get Contents of URL** (Inhalte von URL abrufen):
   - URL: `Server` followed by `/api/v1/imports`
   - Method: **POST**
   - Headers: `Authorization` = `Auth`
   - Request Body: **Form**, one field `url` (Text) = **Item from List**
9. **Otherwise** (Sonst): **Repeat with Each** (Mit jedem wiederholen) item in **Shortcut Input**:
   - **Convert Image** (Bild konvertieren): **Repeat Item** to **JPEG**, quality about 0.8, **Preserve Metadata** off.
   - **Resize Image** (Bildgröße ändern): **Converted Image**, by **Longest Edge**, `2000`.
10. After **End Repeat**: **Get Contents of URL**:
    - URL: `Server` followed by `/api/v1/imports`
    - Method: **POST**
    - Headers: `Authorization` = `Auth`
    - Request Body: **Form**, one field `files` of type **File** = **Repeat Results** (Wiederholungsergebnisse)
11. **End If** (Ende Wenn). Then **Get Dictionary Value** (Wörterbuchwert abrufen): key `id` in **If Result** (Wenn-Ergebnis).
12. **If** **Dictionary Value** **has any value**:
    - **Show Notification** (Mitteilung anzeigen): `An Stovie geschickt. Du findest es unter „Offene Importe“.`
13. **Otherwise**:
    - **Get Dictionary Value**: key `detail` in **If Result**, then **Show Alert** (Hinweis anzeigen): `Nicht importiert:` followed by **Dictionary Value**.
14. **End If**.

## 3. Use it

- **Safari:** open a recipe, tap **Share** → **Zu Stovie**.
- **Photos:** select up to 10 pages of one recipe, tap **Share** → **Zu Stovie**. All selected photos become one recipe.
- **Other apps** (Instagram, Chefkoch, …): **Share** → **Zu Stovie** works whenever the app shares a link.

## Troubleshooting

| Message | Cause |
|---|---|
| Nothing in "Offene Importe", alert without text | The token is wrong, revoked or expired (`401`). Create a new one and replace it in action 3. |
| `Zu viele KI-Importe. …` | More than 20 AI imports in one hour. |
| `Bitte 1 bis 10 Bilder auswählen.` | More than 10 photos selected. |
| The Shortcut cannot connect | The server is not reachable from the phone, or not over HTTPS. |

Sharing plain text is not supported by the Shortcut; paste it in Stovie under **Neues Rezept → Text einfügen**.
