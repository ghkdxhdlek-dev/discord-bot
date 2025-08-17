import os
import random
import discord
from discord import app_commands
from discord.ext import commands

# ───── Bot 설정
intents = discord.Intents.default()
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

# ✅ 기본 입장/퇴장 채널
JOIN_CHANNEL_ID  = 0
LEAVE_CHANNEL_ID = 0

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user}")
    await bot.tree.sync()

# ───── 입퇴장 이벤트
@bot.event
async def on_member_join(member: discord.Member):
    channel = member.guild.get_channel(JOIN_CHANNEL_ID)
    if channel:
        embed = discord.Embed(
            title="✅ 새 유저 입장!",
            description=f"**{member.name}** 님이 서버에 들어왔습니다!"
        )
        embed.set_thumbnail(url=member.avatar.url if member.avatar else None)
        embed.add_field(name="계정 생성일", value=member.created_at.strftime("%Y-%m-%d %H:%M"), inline=False)
        embed.add_field(name="현재 서버 멤버 수", value=f"{member.guild.member_count} 명", inline=False)
        await channel.send(embed=embed)

@bot.event
async def on_member_remove(member: discord.Member):
    channel = member.guild.get_channel(LEAVE_CHANNEL_ID)
    if channel:
        embed = discord.Embed(
            title="❌ 유저 퇴장",
            description=f"**{member.name}** 님이 서버를 떠났습니다."
        )
        embed.set_thumbnail(url=member.avatar.url if member.avatar else None)
        await channel.send(embed=embed)

# ───── 채널 설정 명령어 (관리자)
@bot.tree.command(name="setjoinchannel", description="입장 메시지를 전송할 채널 설정")
@app_commands.checks.has_permissions(administrator=True)
async def set_join_channel(inter, channel: discord.TextChannel):
    global JOIN_CHANNEL_ID
    JOIN_CHANNEL_ID = channel.id
    await inter.response.send_message(f"✅ 입장 채널이 <#{channel.id}> 로 설정되었습니다.", ephemeral=True)

@bot.tree.command(name="setleavechannel", description="퇴장 메시지를 전송할 채널 설정")
@app_commands.checks.has_permissions(administrator=True)
async def set_leave_channel(inter, channel: discord.TextChannel):
    global LEAVE_CHANNEL_ID
    LEAVE_CHANNEL_ID = channel.id
    await inter.response.send_message(f"✅ 퇴장 채널이 <#{channel.id}> 로 설정되었습니다.", ephemeral=True)

# ───── /mod 그룹 (관리자)
mod_group = app_commands.Group(name="mod", description="관리자 명령어")
warn_count = {}
admin_only = app_commands.checks.has_permissions(administrator=True)

@mod_group.command(name="warn", description="경고 부여 (5회시 자동 밴)")
@admin_only
async def warn(inter, user: discord.Member, reason: str):
    warn_count[user.id] = warn_count.get(user.id, 0) + 1
    await inter.response.send_message(f"{user.mention} 경고 부여 ({reason}) → 현재 {warn_count[user.id]}회")
    if warn_count[user.id] >= 5:
        await user.ban(reason="경고 누적 5회")
        await inter.followup.send(f"{user.mention} 경고 누적 5회 → 자동 밴")

@mod_group.command(name="warn_check", description="경고 확인")
@admin_only
async def warn_check(inter, user: discord.Member):
    await inter.response.send_message(f"{user.mention} 의 경고 수 : {warn_count.get(user.id, 0)}회")

@mod_group.command(name="warn_remove", description="경고 차감")
@admin_only
async def warn_remove(inter, user: discord.Member, count: int = 1):
    warn_count[user.id] = max(0, warn_count.get(user.id, 0) - count)
    await inter.response.send_message(f"{user.mention} 경고 {count}회 차감 → 현재 {warn_count[user.id]}회")

@mod_group.command(name="kick", description="킥")
@admin_only
async def kick(inter, user: discord.Member, reason: str = "사유 없음"):
    await user.kick(reason=reason)
    await inter.response.send_message(f"{user.mention} 를 킥했습니다. (사유: {reason})")

@mod_group.command(name="ban", description="밴")
@admin_only
async def ban(inter, user: discord.Member, reason: str = "사유 없음", delete_message_days: int = 0):
    await user.ban(delete_message_days=delete_message_days, reason=reason)
    await inter.response.send_message(f"{user.mention} 를 밴했습니다. (사유: {reason}, 삭제일수:{delete_message_days})")

bot.tree.add_command(mod_group)

# ───── /util 그룹 (관리자)
util_group = app_commands.Group(name="util", description="유틸리티 명령어")

@util_group.command(name="announce", description="임베드 공지")
@admin_only
async def announce(inter, message: str, channel: discord.TextChannel = None):
    channel = channel or inter.channel
    embed = discord.Embed(description=message)
    await channel.send(embed=embed)
    await inter.response.send_message("📢 공지를 전송했습니다.", ephemeral=True)

@util_group.command(name="say", description="봇이 대신 전송")
@admin_only
async def say(inter, content: str, channel: discord.TextChannel = None, attachment: discord.Attachment = None):
    channel = channel or inter.channel
    files = [await attachment.to_file()] if attachment else None
    await channel.send(content, files=files)
    await inter.response.send_message("✅ 전송 완료", ephemeral=True)

bot.tree.add_command(util_group)

# ───── /ticket_panel (관리자)
@bot.tree.command(name="ticket_panel", description="티켓 패널 생성")
@admin_only
async def ticket_panel(inter, title: str, description: str):
    embed = discord.Embed(title=title, description=description)
    button = discord.ui.Button(label="티켓 열기", style=discord.ButtonStyle.primary)

    async def button_callback(i: discord.Interaction):
        overwrites = {
            i.guild.default_role: discord.PermissionOverwrite(view_channel=False),
            i.user: discord.PermissionOverwrite(view_channel=True)
        }
        channel = await i.guild.create_text_channel(f"ticket-{i.user.name}", overwrites=overwrites)
        await channel.send(f"{i.user.mention} 님의 티켓이 생성되었습니다.")
        await i.response.send_message("✅ 티켓이 생성되었습니다.", ephemeral=True)

    view = discord.ui.View()
    button.callback = button_callback
    view.add_item(button)
    await inter.response.send_message(embed=embed, view=view)

# ───── /fun 그룹 (모두 사용 가능)
fun_group = app_commands.Group(name="fun", description="재미 기능")

@fun_group.command(name="coinflip", description="동전 던지기")
async def coinflip_cmd(inter):
    await inter.response.send_message("🎲 결과: 앞면" if random.randint(0,1) == 0 else "🎲 결과: 뒷면")

@fun_group.command(name="dice", description="주사위 굴리기")
@app_commands.describe(sides="면의 수 (2~100)")
async def dice_cmd(inter, sides: app_commands.Range[int,2,100] = 6):
    await inter.response.send_message(f"🎲 주사위 결과: {random.randint(1, sides)}")

@fun_group.command(name="rps", description="가위바위보")
@app_commands.describe(choice="가위/바위/보")
@app_commands.choices(choice=[
    app_commands.Choice(name="✌️가위", value="scissors"),
    app_commands.Choice(name="✊바위", value="rock"),
    app_commands.Choice(name="✋보",   value="paper")
])
async def rps_cmd(inter, choice: app_commands.Choice[str]):
    mapping = {"✌️가위":"scissors", "✊바위":"rock", "✋보":"paper"}
    bot_pick_kor, bot_pick = random.choice(list(mapping.items()))
    user_pick_kor = choice.name
    wins = {"rock":"scissors", "scissors":"paper", "paper":"rock"}
    result = "비겼어요!" if mapping[user_pick_kor]==bot_pick else (
        "이겼어요!" if wins[mapping[user_pick_kor]]==bot_pick else "졌어요!")
    await inter.response.send_message(f"당신 : {user_pick_kor} | 봇 : {bot_pick_kor} → {result}")

bot.tree.add_command(fun_group)

# ───── /help (관리자만)
@bot.tree.command(name="help", description="명령어 목록 및 설명")
@admin_only
async def help_cmd(inter):
    embed = discord.Embed(title="📌 명령어 목록")
    embed.add_field(name="/mod warn", value="경고 부여 (5회시 자동 밴)", inline=False)
    embed.add_field(name="/mod warn_check", value="경고 확인", inline=False)
    embed.add_field(name="/mod warn_remove", value="경고 차감", inline=False)
    embed.add_field(name="/mod kick", value="킥", inline=False)
    embed.add_field(name="/mod ban", value="밴", inline=False)
    embed.add_field(name="/util announce", value="임베드 공지", inline=False)
    embed.add_field(name="/util say", value="봇이 대신 전송", inline=False)
    embed.add_field(name="/ticket_panel", value="티켓 패널 생성", inline=False)
    embed.add_field(name="/setjoinchannel", value="입장 채널 설정", inline=False)
    embed.add_field(name="/setleavechannel", value="퇴장 채널 설정", inline=False)
    embed.add_field(name="/fun coinflip", value="동전 던지기", inline=False)
    embed.add_field(name="/fun dice", value="주사위 굴리기", inline=False)
    embed.add_field(name="/fun rps", value="가위바위보", inline=False)
    await inter.response.send_message(embed=embed)

# ───── 실행 (토큰을 환경변수에서 읽음)
bot.run(os.getenv("DISCORD_TOKEN"))
