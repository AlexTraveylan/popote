# Installer Popote sur un nouveau PC Windows (toujours allumé)

Objectif : un PC Windows 10/11 du réseau local qui fait tourner Popote en permanence. Les téléphones du foyer ouvrent
`http://<ip-du-pc>:5173`, et Claude (sur ce PC ou un autre) se branche sur le serveur MCP.

Compter 20 à 30 minutes. Il faut : un compte Windows sur le PC, une connexion internet, la clé USB qui contient la
sauvegarde privée (dossier `popote-private-AAAA-MM-JJ_HHMM`).

## 1. Ouvrir un PowerShell

Menu Démarrer → « PowerShell » → Windows PowerShell. Les commandes ci-dessous se tapent dedans.

Windows bloque par défaut l'exécution des scripts `.ps1` : chaque script est donc lancé avec
`powershell -ExecutionPolicy Bypass -File ...`, ce qui ne change aucun réglage du PC. Pour lancer les scripts
directement (`.\scripts\start.ps1`), on peut une fois pour toutes taper :

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## 2. Installer Git puis récupérer le code

```powershell
winget install --id Git.Git --exact
```

Fermer et rouvrir PowerShell (pour que `git` soit connu), puis :

```powershell
cd $HOME
git clone https://github.com/AlexTraveylan/popote
cd popote
```

Si `winget` est introuvable : installer « App Installer » depuis le Microsoft Store.

## 3. Installer les outils et les dépendances

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install.ps1
```

Le script :

1. installe s'ils manquent **uv** (gestionnaire Python, il télécharge lui-même Python 3.14) et **Node.js LTS** ;
2. crée l'environnement Python du back-end (`back\.venv`, via `uv sync`) ;
3. installe les dépendances du front (`front\node_modules`, via `npm ci`) ;
4. crée `back\.env` depuis `back\.env.example` s'il n'existe pas ;
5. construit le front (`front\dist`).

`.venv`, `node_modules` et `dist` ne sont jamais copiés d'un PC à l'autre : ils se recréent avec ce script.
Si une installation winget vient d'avoir lieu et qu'une commande reste introuvable, fermer/rouvrir PowerShell et
relancer le script.

## 4. Restaurer les données privées depuis la clé USB

Brancher la clé (ici en `E:`), puis :

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\restore-private.ps1 -Source E:\
```

Le script prend la sauvegarde `popote-private-*` la plus récente de la clé et copie :

| Sur la clé | Sur le PC | Contenu |
|---|---|---|
| `back.env` | `back\.env` | Membres du foyer, clé OpenAI, modèle |
| `popote.db` | `back\data\popote.db` | Toute la base : recettes, stock, goûts, repas cuisinés, courses |
| `private_seed.json` | `back\data\private_seed.json` | Données de départ privées (servent seulement si la base est vide) |

Sans sauvegarde : éditer `back\.env` à la main (`notepad back\.env`), au minimum `HOUSEHOLD_MEMBERS` ; au premier
lancement, la base est créée avec les recettes et le garde-manger publics de `back\seed\`.

## 5. Premier lancement

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

Le script affiche les adresses. Ouvrir `http://localhost:5173` sur le PC, puis l'adresse « Sur le téléphone » depuis un
téléphone sur le même Wi-Fi. `Ctrl+C` arrête tout.

Si le téléphone n'arrive pas à se connecter, ouvrir le pare-feu (PowerShell **en administrateur** : clic droit sur
PowerShell → « Exécuter en tant qu'administrateur », puis `cd $HOME\popote`) :

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\open-firewall.ps1 -ExposeApi
```

`-ExposeApi` ouvre aussi le port 8000, nécessaire pour utiliser le MCP depuis un autre PC (voir étape 8).
Les règles n'acceptent que les appareils du réseau local.

## 6. Démarrage automatique (PC toujours allumé)

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install-autostart.ps1 -ExposeApi -BackupDir "$HOME\popote-sauvegardes"
```

- Tâche planifiée **« Popote »** : lance Popote en arrière-plan (sans fenêtre) 30 s après chaque ouverture de session,
  avec 3 nouvelles tentatives en cas d'échec.
- Tâche **« Popote sauvegarde »** (si `-BackupDir`) : sauvegarde chaque nuit à 3 h, 30 sauvegardes gardées. Mettre
  plutôt un dossier synchronisé (OneDrive…) ou un disque externe pour survivre à une panne du PC.
- Démarrer tout de suite sans redémarrer : `Start-ScheduledTask -TaskName Popote`.

Pour que Popote revienne seul après une coupure de courant ou une mise à jour Windows :

1. **Ouverture de session automatique** : `Windows + R` → `netplwiz` → décocher « Les utilisateurs doivent entrer un
   nom d'utilisateur et un mot de passe » → saisir le mot de passe du compte. Si la case n'apparaît pas : Paramètres →
   Comptes → Options de connexion → désactiver « Pour plus de sécurité, autoriser uniquement la connexion Windows Hello ».
2. **Pas de veille** : Paramètres → Système → Alimentation → Écran et veille → « Mettre en veille » : **Jamais**
   (sur secteur). L'écran peut s'éteindre, ça ne gêne pas.
3. **Redémarrage après coupure** (facultatif, dans le BIOS/UEFI) : option « Restore on AC power loss » / « After power
   failure » → « Power On ».

## 7. Adresse fixe pour les téléphones

L'adresse `192.168.x.y` du PC peut changer quand la box redémarre. Dans l'interface de la box (Freebox :
`mafreebox.freebox.fr` → Paramètres → DHCP → baux statiques), réserver l'adresse actuelle pour ce PC. Ensuite, sur
chaque téléphone : ouvrir `http://<ip>:5173` et « Ajouter à l'écran d'accueil » pour avoir une icône.

### Accès hors de la maison (facultatif, Tailscale)

Popote n'a pas d'authentification : ne jamais l'ouvrir sur internet (pas de redirection de port sur la box). Pour y
accéder de partout, passer par [Tailscale](https://tailscale.com) (réseau privé limité aux appareils du compte) :

- Activer HTTPS une fois dans la console Tailscale (DNS → HTTPS Certificates). En HTTPS, Safari accepte le
  service worker de Popote : l'app se rouvre instantanément, même quand iOS l'a déchargée ou que le réseau est
  mauvais. Le nom de la machine (`<machine>.<tailnet>.ts.net`) apparaît alors dans les registres publics de
  certificats (sans donner d'accès).
- Tailscale sur le PC (Windows) : `tailscale serve --bg --https=443 http://127.0.0.1:5173`, puis ouvrir
  `https://<machine>.<tailnet>.ts.net` sur le téléphone (Tailscale actif) et l'ajouter à l'écran d'accueil.
- Tailscale déjà installé dans un WSL du même PC : le relais se fait depuis WSL vers le PC Windows vu depuis WSL
  (passerelle par défaut de WSL), qui reste valable en Wi-Fi comme en Ethernet. Cette adresse change quand WSL
  redémarre : un service systemd la recalcule à chaque démarrage. Dans WSL, créer `/usr/local/bin/popote-relay`
  (exécutable) :

  ```bash
  #!/bin/bash
  host=$(ip route | awk '/default/{print $3; exit}')
  tailscale serve --tcp 5173 off >/dev/null 2>&1 || true
  tailscale serve --bg --tcp 5173 "tcp://$host:5173"
  tailscale serve --bg --https=443 "http://$host:5173"
  ```

  puis un service `popote-relay.service` (`Type=oneshot`, `After=tailscaled.service`, `ExecStart=/usr/local/bin/popote-relay`,
  `WantedBy=multi-user.target`) activé avec `sudo systemctl enable --now popote-relay`. Ne pas viser l'adresse
  `192.168.x.y` du PC : elle change si le PC passe du Wi-Fi au câble.
- Adresse à utiliser : `https://<machine>.<tailnet>.ts.net` (`vite preview` accepte les noms `.ts.net`,
  `preview.allowedHosts`). `http://<ip-tailscale>:5173` reste possible mais sans service worker (Safari le réserve
  au HTTPS).

## 8. Brancher Claude sur le MCP

Sur le PC serveur, avec Claude Code installé, le plus simple (skills + MCP) :

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\install-claude.ps1
```

Mode d'emploi complet : [utiliser-avec-claude.md](utiliser-avec-claude.md). À la main :

```powershell
claude mcp add --transport http --scope user popote http://localhost:8000/mcp
```

Depuis un autre PC du réseau (Popote lancé avec `-ExposeApi` et port 8000 ouvert) :

```powershell
claude mcp remove popote --scope user
claude mcp add --transport http --scope user popote http://<ip-du-serveur>:8000/mcp
```

Le serveur accepte les noms `localhost`, `127.0.0.1`, le nom du PC et ses adresses IP du réseau local. Il n'y a pas
d'authentification : ne jamais ouvrir le port 8000 vers internet (pas de redirection de port sur la box).

Vérifier : `claude mcp list` doit afficher `popote ... ✓ Connected`. Puis demander à Claude, par exemple :
« Prépare les courses du drive avec Popote ».

## 9. Vérifier que tout est en ordre

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\status.ps1
```

Affiche l'état de l'API, du front, de l'ouverture réseau, des deux tâches planifiées et les adresses.

## 10. Après la migration, sur l'ancien PC

- Arrêter Popote (`scripts\stop.ps1`, ou fermer les processus `uvicorn` et `node`) pour ne pas avoir deux bases qui
  divergent.
- Rebrancher Claude Code de l'ancien PC sur le serveur (étape 8, « depuis un autre PC »).
- Les téléphones : remplacer l'ancienne adresse par celle du nouveau PC.
