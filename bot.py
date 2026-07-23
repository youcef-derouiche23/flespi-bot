import discord
from discord import app_commands
import requests
import os
import threading
from flask import Flask

FLESPI_TOKEN = os.environ["FLESPI_TOKEN"]
DISCORD_TOKEN = os.environ["DISCORD_TOKEN"]

# --- Mini serveur web pour Render + UptimeRobot ---
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot actif"

def run_web():
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

# --- Bot Discord ---
intents = discord.Intents.default()
client = discord.Client(intents=intents)
tree = app_commands.CommandTree(client)

def flespi_get(url):
    headers = {"Authorization": f"FlespiToken {FLESPI_TOKEN}"}
    return requests.get(url, headers=headers).json()

@tree.command(name="position", description="Position actuelle d'un véhicule")
async def position(interaction: discord.Interaction, vehicule_id: str):
    data = flespi_get(f"https://flespi.io/gw/devices/{vehicule_id}/telemetry/position")
    if data["result"] and "telemetry" in data["result"][0]:
        t = data["result"][0]["telemetry"]
        lat = t.get("position.latitude", {}).get("value", "N/A")
        lon = t.get("position.longitude", {}).get("value", "N/A")
        speed = t.get("position.speed", {}).get("value", "N/A")
        await interaction.response.send_message(
            f"📍 **Véhicule {vehicule_id}** : {lat}, {lon} — vitesse {speed} km/h"
        )
    else:
        await interaction.response.send_message(f"❌ Aucune donnée pour {vehicule_id}")

@tree.command(name="statut", description="Statut d'un véhicule (batterie, contact, GSM)")
async def statut(interaction: discord.Interaction, vehicule_id: str):
    champs = "battery.level,external.powersource.status,engine.ignition.status,gsm.signal.level,vehicle.mileage"
    data = flespi_get(f"https://flespi.io/gw/devices/{vehicule_id}/telemetry/{champs}")
    if data["result"] and "telemetry" in data["result"][0]:
        t = data["result"][0]["telemetry"]
        battery = t.get("battery.level", {}).get("value", "N/A")
        power = t.get("external.powersource.status", {}).get("value", "N/A")
        ignition = t.get("engine.ignition.status", {}).get("value", "N/A")
        gsm = t.get("gsm.signal.level", {}).get("value", "N/A")
        mileage = t.get("vehicle.mileage", {}).get("value", "N/A")
        await interaction.response.send_message(
            f"🔋 **Véhicule {vehicule_id}**\n"
            f"Batterie : {battery}% — Alimentation externe : {'✅' if power else '❌'}\n"
            f"Contact : {'🟢 ON' if ignition else '🔴 OFF'} — GSM : {gsm}%\n"
            f"Kilométrage : {mileage} km"
        )
    else:
        await interaction.response.send_message(f"❌ Aucune donnée pour {vehicule_id}")

@tree.command(name="liste-vehicules", description="Liste tous les véhicules suivis")
async def liste_vehicules(interaction: discord.Interaction):
    data = flespi_get("https://flespi.io/gw/devices/all")
    if data["result"]:
        noms = "\n".join([f"• {d['name']} (ID: {d['id']})" for d in data["result"]])
        await interaction.response.send_message(f"🚗 Véhicules suivis :\n{noms}")
    else:
        await interaction.response.send_message("❌ Aucun véhicule trouvé")

@client.event
async def on_ready():
    await tree.sync()
    print(f"Bot connecté : {client.user}")

# Lance le serveur web dans un thread séparé, puis le bot Discord
if __name__ == "__main__":
    threading.Thread(target=run_web).start()
    client.run(DISCORD_TOKEN)
