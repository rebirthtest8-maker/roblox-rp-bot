import os
import random
import discord
from discord import app_commands
from discord.ext import commands, tasks

# Konfiguracja intencji bota
intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

# Konfiguracja ID ról i kanałów
ROLE_UNVERIFIED = 1586116868547158158
ROLE_VERIFIED = 1586116976227516537

CHANNEL_VERIFICATION = 1586132243636813844
CHANNEL_PING_ROLES = 1586132909335781559
CHANNEL_STATS_TOTAL = 1586116702519693374
CHANNEL_STATS_VERIFIED = 1586131728035090656
CHANNEL_TICKET = 1586137507173761146
CATEGORY_TICKET = 1586146858177273917

ROLE_PING_ALL = 1586117327357874286
ROLE_PING_FREE = 1586117441707057152
ROLE_PING_PAID = 1586117471969214464

# Lista grafik weryfikacyjnych i ich kodów
CAPTCHAS = [
    {
        "url": "https://cdn.discordapp.com/attachments/1255885337859719250/1586143350157746196/Neonowy_ekran_kodu_482719.png?ex=6b303a9b&is=6b2ee91b&hm=91e0a847d0638b530b42e0a4bca1a391422acc1acd2f148327c3372865e44f7d&",
        "code": "482719"
    },
    {
        "url": "https://cdn.discordapp.com/attachments/1255885337859719250/1586143482538496010/Kod_917563_w_neonowej_oprawie.png?ex=6b303abb&is=6b2ee93b&hm=274313d5f63dfb532c246309579207ad81fd4cca425cc546cf27a317ba8bb8db&",
        "code": "917563"
    },
    {
        "url": "https://cdn.discordapp.com/attachments/1255885337859719250/1586144237764743330/Futurystyczny_neonowy_kod_684325.png?ex=6b303b6f&is=6b2ee9ef&hm=d5d5fe023752fd740cccf1814bef575bd07fafd1d960b314a14a6856f786cb77&",
        "code": "684325"
    },
    {
        "url": "https://cdn.discordapp.com/attachments/1255885337859719250/1586144324377247804/Neonowy_kod_190259_w_futurystycznej_ramie.png?ex=6b303b84&is=6b2eea04&hm=3686c162162d490794e4b24063e4c63a69ed88f24bb5754a5c06e3d2bb36f76f&",
        "code": "190259"
    },
    {
        "url": "https://cdn.discordapp.com/attachments/1255885337859719250/1586144447387799652/Neonowy_numer_934456.png?ex=6b303ba1&is=6b2eea21&hm=408224b7ff924229393ac7afba85a62d0ed57e6df047228ab979f58e5e2eb008&",
        "code": "934456"
    },
    {
        "url": "https://cdn.discordapp.com/attachments/1255885337859719250/1586144594150686880/Neonowy_panel_technologiczny_533659.png?ex=6b303bc4&is=6b2eea44&hm=c21bf8b40943771315afa3ecbae1471b22f943dc5c0722765462cb836cf8d6be&",
        "code": "533659"
    }
]

# --- WERYFIKACJA (MODAL I WIDOKI) ---

class VerificationModal(discord.ui.Modal):
    def __init__(self, correct_code: str, lang: str):
        title = "Kod weryfikacyjny" if lang == "pl" else "Verification code"
        super().__init__(title=title)
        self.correct_code = correct_code
        self.lang = lang

        self.code_input = discord.ui.TextInput(
            label="Przepisz kod z obrazka:" if lang == "pl" else "Rewrite the code from the image:",
            placeholder="123456",
            min_length=6,
            max_length=6,
            required=True
        )
        self.add_item(self.code_input)

    async def on_submit(self, interaction: discord.Interaction):
        user_code = self.code_input.value.strip()
        if user_code == self.correct_code:
            member = interaction.user
            guild = interaction.guild
            
            role_add = guild.get_role(ROLE_VERIFIED)
            role_remove = guild.get_role(ROLE_UNVERIFIED)

            try:
                if role_add:
                    await member.add_roles(role_add)
                if role_remove and role_remove in member.roles:
                    await member.remove_roles(role_remove)
                
                msg = "Pomyślnie zweryfikowano! Otrzymałeś dostęp do serwera." if self.lang == "pl" else "Successfully verified! You received access to the server."
                await interaction.response.send_message(content=msg, ephemeral=True)
            except discord.Forbidden:
                msg = "Błąd: Brak uprawnień bota do modyfikacji Twoich ról." if self.lang == "pl" else "Error: Bot has insufficient permissions to modify your roles."
                await interaction.response.send_message(content=msg, ephemeral=True)
        else:
            msg = "Wprowadzony kod jest niepoprawny! Spróbuj ponownie od początku klikając przycisk wyboru języka." if self.lang == "pl" else "The code you entered is incorrect! Restart verification from the beginning by clicking language button again."
            await interaction.response.send_message(content=msg, ephemeral=True)


class CaptchaActionView(discord.ui.View):
    def __init__(self, correct_code: str, lang: str):
        super().__init__(timeout=180)
        self.correct_code = correct_code
        self.lang = lang

        label = "Wpisz" if lang == "pl" else "Enter"
        btn = discord.ui.Button(label=label, style=discord.ButtonStyle.success)
        btn.callback = self.on_click
        self.add_item(btn)

    async def on_click(self, interaction: discord.Interaction):
        await interaction.response.send_modal(VerificationModal(self.correct_code, self.lang))


class VerificationMainView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="POLSKI 🇵🇱", style=discord.ButtonStyle.primary, custom_id="verify_start_pl")
    async def polish_start(self, interaction: discord.Interaction, button: discord.ui.Button):
        captcha = random.choice(CAPTCHAS)
        embed = discord.Embed(
            title="Weryfikacja Konta",
            description="Rozwiąż poniższy kod CAPTCHA, aby zweryfikować swoją tożsamość.\nKliknij przycisk **Wpisz** pod tym komunikatem, a następnie podaj odczytany kod.",
            color=discord.Color.blue()
        )
        embed.set_image(url=captcha["url"])
        await interaction.response.send_message(embed=embed, view=CaptchaActionView(captcha["code"], "pl"), ephemeral=True)

    @discord.ui.button(label="ENGLISH 🇬🇧", style=discord.ButtonStyle.primary, custom_id="verify_start_en")
    async def english_start(self, interaction: discord.Interaction, button: discord.ui.Button):
        captcha = random.choice(CAPTCHAS)
        embed = discord.Embed(
            title="Account Verification",
            description="Solve the CAPTCHA code below to verify your identity.\nClick the **Enter** button below, then provide the code shown in the image.",
            color=discord.Color.blue()
        )
        embed.set_image(url=captcha["url"])
        await interaction.response.send_message(embed=embed, view=CaptchaActionView(captcha["code"], "en"), ephemeral=True)


# --- PING ROLES (WIDOKI) ---

class PingRolesView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    async def toggle_role(self, interaction: discord.Interaction, role_id: int):
        member = interaction.user
        role = interaction.guild.get_role(role_id)
        if not role:
            await interaction.response.send_message("Rola nie istnieje.", ephemeral=True)
            return

        if role in member.roles:
            await member.remove_roles(role)
            await interaction.response.send_message(f"Usunięto rolę: {role.mention}", ephemeral=True)
        else:
            await member.add_roles(role)
            await interaction.response.send_message(f"Dodano rolę: {role.mention}", ephemeral=True)

    @discord.ui.button(label="PING ALL", style=discord.ButtonStyle.primary, custom_id="ping_all_btn")
    async def toggle_all(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.toggle_role(interaction, ROLE_PING_ALL)

    @discord.ui.button(label="PING FREE", style=discord.ButtonStyle.success, custom_id="ping_free_btn")
    async def toggle_free(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.toggle_role(interaction, ROLE_PING_FREE)

    @discord.ui.button(label="PING PAID", style=discord.ButtonStyle.danger, custom_id="ping_paid_btn")
    async def toggle_paid(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.toggle_role(interaction, ROLE_PING_PAID)


# --- TICKETY (ZAMKNIĘCIE I WYBÓR KATEGORII) ---

class TicketCloseButton(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Zamknij Ticket / Close Ticket", style=discord.ButtonStyle.danger, custom_id="close_ticket_btn")
    async def close(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Zamykanie kanału za chwilę...", ephemeral=True)
        await interaction.channel.delete()


class TicketTopicView(discord.ui.View):
    def __init__(self, lang: str):
        super().__init__(timeout=180)
        self.lang = lang

        if lang == "pl":
            self.add_item(discord.ui.Button(label="Pomoc", style=discord.ButtonStyle.primary, custom_id="topic_pl_pomoc"))
            self.add_item(discord.ui.Button(label="Zakup", style=discord.ButtonStyle.success, custom_id="topic_pl_zakup"))
            self.add_item(discord.ui.Button(label="Partnerstwo", style=discord.ButtonStyle.secondary, custom_id="topic_pl_partnerstwo"))
        else:
            self.add_item(discord.ui.Button(label="Help", style=discord.ButtonStyle.primary, custom_id="topic_en_help"))
            self.add_item(discord.ui.Button(label="Purchase", style=discord.ButtonStyle.success, custom_id="topic_en_purchase"))
            self.add_item(discord.ui.Button(label="Partnership", style=discord.ButtonStyle.secondary, custom_id="topic_en_partnership"))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        custom_id = interaction.data["custom_id"]
        topic = custom_id.split("_")[-1]
        await self.create_ticket_channel(interaction, topic)
        return True

    async def create_ticket_channel(self, interaction: discord.Interaction, topic: str):
        guild = interaction.guild
        category = guild.get_channel(CATEGORY_TICKET)
        if not category:
            await interaction.response.send_message("Błąd konfiguracji kategorii ticketów na serwerze.", ephemeral=True)
            return

        username = interaction.user.name.lower()
        
        # Wybór odpowiedniego prefixu na podstawie typu zgłoszenia
        if self.lang == "pl":
            prefix = {"pomoc": "p-", "zakup": "z-", "partnerstwo": "p-"}.get(topic, "t-")
        else:
            prefix = {"help": "h-", "purchase": "pu-", "partnership": "pa-"}.get(topic, "t-")

        channel_name = f"{prefix}{username}"

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True, embed_links=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }

        channel = await guild.create_text_channel(
            name=channel_name,
            category=category,
            overwrites=overwrites
        )

        embed = discord.Embed(color=discord.Color.green())
        
        if self.lang == "pl":
            embed.title = f"ZGŁOSZENIE — {topic.upper()}"
            if topic == "pomoc":
                embed.description = "Witaj! Opisz szczegółowo swój problem, z którym się zmagasz. Nasz zespół wsparcia pomoże Ci tak szybko, jak to możliwe."
            elif topic == "zakup":
                embed.description = "Dziękujemy za chęć zakupu! Opisz dokładnie co chciałbyś zakupić na naszym serwerze i podaj szczegóły."
            elif topic == "partnerstwo":
                embed.description = "Witaj! Podaj link do swojego serwera, dokładnie go opisz (ilość członków, tematyka) oraz przedstaw swoją ofertę współpracy."
        else:
            embed.title = f"TICKET — {topic.upper()}"
            if topic == "help":
                embed.description = "Hello! Please describe your issue in detail. Our support team will respond as soon as possible."
            elif topic == "purchase":
                embed.description = "Thank you for wanting to make a purchase! Please describe what you want to buy on our server and provide any helpful details."
            elif topic == "partnership":
                embed.description = "Hello! Please provide your server invitation link, describe the server (member count, theme), and outline your partnership proposal."

        await channel.send(content=f"{interaction.user.mention}", embed=embed, view=TicketCloseButton())
        await interaction.response.send_message(f"Kanał zgłoszenia został pomyślnie stworzony: {channel.mention}", ephemeral=True)


class TicketMainView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="POLSKI 🇵🇱", style=discord.ButtonStyle.primary, custom_id="ticket_lang_pl")
    async def lang_pl(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Wybierz temat Twojego zgłoszenia:", view=TicketTopicView("pl"), ephemeral=True)

    @discord.ui.button(label="ENGLISH 🇬🇧", style=discord.ButtonStyle.primary, custom_id="ticket_lang_en")
    async def lang_en(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Select the topic of your ticket:", view=TicketTopicView("en"), ephemeral=True)


# --- CYKLICZNE AKTUALIZOWANIE STATYSTYK ---

@tasks.loop(minutes=10)
async def update_stats_channels():
    await bot.wait_until_ready()
    ch1 = bot.get_channel(CHANNEL_STATS_TOTAL)
    ch2 = bot.get_channel(CHANNEL_STATS_VERIFIED)

    if ch1:
        try:
            await ch1.edit(name=f"Użytkownicy: {ch1.guild.member_count}")
        except Exception as e:
            print(f"Błąd zmiany nazwy kanału statystyki ogólnej: {e}")

    if ch2:
        try:
            guild = ch2.guild
            role = guild.get_role(ROLE_VERIFIED)
            verified_count = 0
            if role:
                verified_count = sum(1 for member in guild.members if role in member.roles)
            await ch2.edit(name=f"Zweryfikowani: {verified_count}")
        except Exception as e:
            print(f"Błąd zmiany nazwy kanału statystyki zweryfikowanych: {e}")


# --- ZDARZENIA I REJESTRACJA WIDOKÓW TRWAŁYCH ---

@bot.event
async def on_member_join(member: discord.Member):
    role = member.guild.get_role(ROLE_UNVERIFIED)
    if role:
        try:
            await member.add_roles(role)
        except discord.Forbidden:
            pass


class BotClient(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        # Trwała rejestracja widoków w pamięci bota na wypadek restartu
        self.add_view(VerificationMainView())
        self.add_view(PingRolesView())
        self.add_view(TicketMainView())
        self.add_view(TicketCloseButton())
        
        # Start pętli statystyk
        update_stats_channels.start()

    async def on_ready(self):
        print(f"Bot uruchomiony i zalogowany jako {self.user}")
        await self.tree.sync()


bot = BotClient()

# --- ADMIN SLASCH COMMANDS ---

@bot.tree.command(name="weryfikacja", description="Tworzy i wysyła panel weryfikacji na wyznaczony kanał.")
@app_commands.checks.has_permissions(administrator=True)
async def cmd_weryfikacja(interaction: discord.Interaction):
    channel = interaction.guild.get_channel(CHANNEL_VERIFICATION)
    if not channel:
        await interaction.response.send_message("Błąd: Nie znaleziono kanału weryfikacji.", ephemeral=True)
        return

    embed = discord.Embed(
        title="WERYFIKACJA / VERIFICATION",
        description="Aby otrzymać pełny dostęp do serwera, wybierz swój język klikając przycisk poniżej.\n\nTo unlock the rest of the server, select your language below.",
        color=discord.Color.blue()
    )
    await channel.send(embed=embed, view=VerificationMainView())
    await interaction.response.send_message("Panel weryfikacji został pomyślnie wysłany.", ephemeral=True)


@bot.tree.command(name="ping-roles", description="Tworzy i wysyła panel powiadomień/ról pingujących.")
@app_commands.checks.has_permissions(administrator=True)
async def cmd_ping_roles(interaction: discord.Interaction):
    channel = interaction.guild.get_channel(CHANNEL_PING_ROLES)
    if not channel:
        await interaction.response.send_message("Błąd: Nie znaleziono kanału dla panelu ról.", ephemeral=True)
        return

    embed = discord.Embed(
        title="POWIADOMIENIA / NOTIFICATIONS",
        description="Wybierz interesujące Cię powiadomienia, klikając odpowiednie przyciski poniżej.\nPonosne kliknięcie usunie wybraną rolę.\n\nChoose notifications by clicking the buttons. Click again to remove.",
        color=discord.Color.purple()
    )
    await channel.send(embed=embed, view=PingRolesView())
    await interaction.response.send_message("Panel ról wysłany pomyślnie.", ephemeral=True)


@bot.tree.command(name="ticket", description="Tworzy i wysyła panel do tworzenia ticketów na kanale.")
@app_commands.checks.has_permissions(administrator=True)
async def cmd_ticket(interaction: discord.Interaction):
    channel = interaction.guild.get_channel(CHANNEL_TICKET)
    if not channel:
        await interaction.response.send_message("Błąd: Nie znaleziono kanału ticketów.", ephemeral=True)
        return

    embed = discord.Embed(
        title="Zgłoszenia / Support Tickets",
        description="Jeżeli potrzebujesz pomocy administracji, kliknij poniższy przycisk z wybranym językiem, aby otworzyć ticket.\n\nIf you need support, click the language button below to create a ticket.",
        color=discord.Color.green()
    )
    await channel.send(embed=embed, view=TicketMainView())
    await interaction.response.send_message("Panel zgłoszeń został wysłany.", ephemeral=True)


# Start bota (token pobierany automatycznie z Railway)
bot.run(os.environ.get("DISCORD_TOKEN"))
