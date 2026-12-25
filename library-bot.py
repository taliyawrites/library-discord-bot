import discord
import os
import datetime
import random
import string
import asyncio
import time
import calendar
import traceback
import json
import jaro
import math


from dotenv import load_dotenv
from discord.ext import tasks
from discord import app_commands
from pyairtable import Api
from typing import Optional


load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')
GUILD = int(os.getenv('GUILD_ID'))
GENERAL = int(os.getenv('GENERAL_CHANNEL'))
OPTIONS_ROLE = int(os.getenv('ROLE_ID_OPTIONS'))
ALT_OPTIONS_ROLE = int(os.getenv('ROLE_ID_OPTIONS_ALT'))
WINNER_ROLE = int(os.getenv('ROLE_ID_WINNER'))
airtable_api = Api(os.getenv('AIRTABLE_TOKEN'))

ABYSS = int(os.getenv('ABYSS'))
HORNYJAIL = int(os.getenv('HORNYJAIL'))
VSPOT = int(os.getenv('VSPOT'))
PETS = int(os.getenv('PETS'))
GYM = int(os.getenv('GYM'))
RR = int(os.getenv('RR'))
GEN = int(os.getenv('GEN'))
PICS = int(os.getenv('PICS'))
VNS = int(os.getenv('VNS'))
WRITING = int(os.getenv('WRITING'))


BIRTHDAY_CHANNEL = int(os.getenv('BIRTHDAY_CHANNEL'))
COMMAND_SERVER = int(os.getenv('COMMAND_GUILD'))
COMMAND_CHANNEL_ID = int(os.getenv('COMMAND_CHANNEL')) 


WINNERS_FILENAME = "recentwinners.txt"
AUDIOS_FILENAME = "recentaudios.txt"
OPTIONS_FILENAME = "remaining.txt"
COUNTER_FILENAME = "count.txt"
RECORD_FILENAME = "record.txt"
ARCHIVE_FILENAME = "voice-note-archive.txt"
REQUESTS_FILENAME = "snack-requests.json"
BIRTHDAY_FILENAME = "birthdays.json"
LIVETIMES_FILENAME = "livetimes.txt"
EVENTS_FILENAME = "event-schedule.json"
TAGS_FILENAME = "updatedtags.txt"
PIPPIN_FILENAME = "pippin-pics.txt"
GULL_FILENAME = "abode.txt"
THREADS_FILENAME = "threads-list.txt"

# run daily tasks at 1pm eastern time (6pm UTC+1)
HOUR, MINUTE = 18, 0
MIDNIGHT = 5
REMINDER_HOURS = [5, 9, 13, 17, 21, 1]




# AUDIO FUNCTIONS here #


# AUDIO OBJECTS #
class Audio:
    def __init__(self, raw_data):
        self.raw_data = raw_data

    def parsed_data(self):
        # formats airtable data into list [name, tags, etc]
        fields = list(self.raw_data.items())[2][1]
        return list(fields.items())

    def recordID(self):
        return list(self.raw_data.items())[0][1]

    def name(self):
        for entry in self.parsed_data():
            if entry[0]=='Title':
                return entry[1].replace("’","'").replace('“','"').replace('”','"').replace("‘","'").strip()
        return 'WARNING: no name found'

    def tag_string(self):
        for entry in self.parsed_data():
            if entry[0]=='Tags':
                return entry[1] + '\n'
        return ''

    def tags(self):
        for entry in self.parsed_data():
            if entry[0]=='Tags':
                # convert string of tags "[a] [b] [c] [d]" into a list {a,b,c,d}
                raw_string = entry[1].strip()
                tag_string = raw_string[1:-1].lower()
                return tag_string.split('] [')
        return []

    def link(self):
        for entry in self.parsed_data():
            if entry[0]=='Audio Post Link':
                if "darksideplayground" in entry[1].lower():
                    return self.soundgasm_link()
                else:
                    return entry[1]
        return 'WARNING: no link found'

    def raw_link(self):
        for entry in self.parsed_data():
            if entry[0]=='Audio Post Link':
                return entry[1]
        return 'WARNING: no link found'

    def soundgasm_link(self):
        for entry in self.parsed_data():
            if entry[0]=='Direct Soundgasm Link':
                return entry[1]
        return ''

    def date(self):
        for entry in self.parsed_data():
            if entry[0]=='Simplified Date':
        #         return ' (' +  entry[1] + ')'
        # return ''
                datestring = entry[1]
                datelist = datestring.split('/')
                return [int(x) for x in datelist]

    def age(self):
        current = datetime.datetime.now()
        now = (current.year)*12 + current.month
        audiodate = self.date()
        date = audiodate[0] + audiodate[1]*12
        return (now - date)

    def date_long(self):
        for entry in self.parsed_data():
            if entry[0]=='Date':
                datestring = entry[1]
                datelist = datestring.split('-')
                date_full = [int(x) for x in datelist]
        return date_full[0]*365 + date_full[1]*30 + date_full[2]

    def series(self):
        for entry in self.parsed_data():
            if entry[0]=='Series Name':
                return '\n Series: ' + entry[1] + '\n'
        return ''

    def writer(self):
        for entry in self.parsed_data():
            if entry[0]=='Scriptwriter':
                if entry[1] != 'Vel':
                    return 'Scriptwriter: ' + entry[1]
        return ''

    def scriptlink(self):
        for entry in self.parsed_data():
            if entry[0]=='Script URL':
                return " (script available [here!](" + entry[1] + "))"
        return ''

    def description(self):
        for entry in self.parsed_data():
            if entry[0]=='Description':
                content = entry[1] + '\n \n'
                # if "darksideplayground" in self.link():
                #     content += f"**Here's a [direct link]({self.soundgasm_link()}) to the audio while DSP is down!** \n\n"
                return '\n' + content
        return ''

    def characters(self):
        for entry in self.parsed_data():
            if entry[0]=='Recurring Characters':
                return entry[1]
        return ''

    def duration(self):
        for entry in self.parsed_data():
            if entry[0]=='Duration':
                return entry[1]
        return 0

    # format a post for the audio
    def discord_post(self):
        post_body = self.tag_string() + self.series() + self.description() + self.writer() + self.scriptlink()
        return discord.Embed(title = self.name(), url = self.link(), description = post_body)

    # exclude certain audios from showing up as a random choice or the audio of the day
    def allowed_choice(self):
        if self.name() == 'A Pool Party Turns Into a Fucking Competition' or self.name() == 'I Brought a Friend to Help Spoil You':
            return False
        else:
            return True


class Button(discord.ui.View):
    def __init__(self, response, timeout=3600):
        super().__init__(timeout=timeout)
        self.response = response
    @discord.ui.button(label = "See Full Results", style = discord.ButtonStyle.blurple)
    async def this_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        await interaction.followup.send(embed = self.response[0])
        for msg in self.response[1:]:
            try: 
                await interaction.channel.send(embed = msg)
            except:
                await interaction.channel.send(file = msg)



class TagButton(discord.ui.View):
    def __init__(self, tags, audioID, names, wallbreak, tagQ, userID, timeout=3600):
        super().__init__(timeout=timeout)
        self.tags = tags
        self.audioID = audioID
        self.tagQ = tagQ
        self.names = names
        self.wallbreak = wallbreak
        self.userID = userID
    @discord.ui.button(label = "Accept Tags", style = discord.ButtonStyle.blurple)
    async def this_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        taggedaudio = push_masterlist_update(interaction, self.audioID, self.tags, self.names, self.wallbreak, self.tagQ, self.userID)
        await interaction.followup.send(content = "Tags successfully updated!",embed = taggedaudio.discord_post())
    @discord.ui.button(label = "Reject Tags", style = discord.ButtonStyle.blurple)
    async def this_button_2(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        await interaction.followup.send("Tags not updated — edit tag dictionary or discuss in channel to resolve the issue!")


# class RoleButton(discord.ui.View):
#     def __init__(self):
#         super().__init__(timeout=None)
#     @discord.ui.button(label = "Sign me back up for Good Girl of the Day!", style = discord.ButtonStyle.blurple)
#     async def this_button(self, interaction: discord.Interaction, button: discord.ui.Button):
#         await interaction.response.defer()
#         member = client.get_guild(GUILD).get_member(interaction.user.id)
#         await member.add_roles(client.get_guild(GUILD).get_role(OPTIONS_ROLE))
#         await interaction.followup.send("Role has been successfully re-added!")



# FILTERING AUDIOS BY TAG #

# extracts tag from !randomaudio request 
def get_tags(message):
    tag_raw = message.strip()
    tag = tag_raw.replace("][","] [").replace("]  [","] [")

    if len(tag) == 0:
        return None
    if tag[0] == '[':
        # works regardless of whether or not square brackets were used
        tags = tag[1:-1]
        tag_list = tags.split('] [')
    else:
        tag_list = [tag]

    # rewrite tags in canonical form
    return [tag_dictionary.get(t,t) for t in tag_list]

# select audios with a specified tag
def tagged_options(audios, tags):
    options = []
    for audio in audios:
        if sorted(list(set(audio.tags()).intersection(tags))) == sorted(tags):
            options.append(audio)
    return options

# choose a random audio, optional argument to specify a tag 
def random_audio(audios, tag=None):
    if tag is not None:
        options = tagged_options(audios,tag)
        if len(options) != 0:
            return random.choice(options)
        else:
            return None
    else:
        return random.choice(audios)





# SEARCHING THROUGH AUDIOS # 

# sort audios chronologically
def age_sort(audio):
    return audio.date_long()

# search to see if phrase appears in any titles
def title_matches(phrase):
    matching = []
    for audio in audio_choices:
        if phrase.lower() in audio.name().lower().replace("&","and"):
            matching.append(audio)
    matching.sort(key = age_sort)
    return matching

# search to see if any part of the phrase appears in any titles
def inexact_matches_old(phrase):
    matching = []
    closer_matches = []
    closest_matches = []
    search_terms = phrase.split(" ")
    too_common_words = ["the","a","an","is","on","for","you","my","i","to","me","up","and","are","with","your","by","part","of","pt","pt.","ep","ep."]
    search_words = []
    full_matches = []
    for word in search_terms:
        if word not in too_common_words and (len(word) > 2 or word.isnumeric() or word == "bi" or word == "ex"):
            search_words.append(word)

    for audio in audio_choices:
        audio_name = audio.name().lower().replace("&","and")
        overlap = 0
        numeric_overlap = 0
        for word in search_words:
            if word in audio_name:
                overlap += 1
                if word.isnumeric():
                    numeric_overlap += 1
        if (overlap - numeric_overlap) > 0:
            matching.append(audio)
        if overlap == len(search_words):
            closest_matches.append(audio)
        if overlap == len(search_words) or (numeric_overlap > 0 and (overlap - numeric_overlap) > 0):
            closer_matches.append(audio)

    if len(closer_matches) == 0 and (len(matching) == 0 or len(matching) > 5): 
        new_matching, new_closer = [], []
        for audio in audio_choices:
            audio_name = audio.name().lower().replace("&","and").replace("\'","")
            overlap = 0
            numeric_overlap = 0
            for word in search_words:
                if word in audio_name:
                    overlap += 1
                    if word.isnumeric():
                        numeric_overlap += 1
            if (overlap - numeric_overlap) > 0:
                new_matching.append(audio)
            if overlap == len(search_words) or (numeric_overlap > 0 and (overlap - numeric_overlap) > 0):
                new_closer.append(audio)
        if (len(closer_matches) == 0 and len(new_closer) != 0) or (len(new_closer) < len(closer_matches)) or (len(new_matching) < len(matching)):
            closer_matches = new_closer
            matching = new_matching
    # refine for BEST match


    if len(closest_matches) == 0:
        closest_matches = closer_matches
    if len(closest_matches) != 0:
        closest_matches.sort(key = age_sort)
    matching.sort(key = age_sort)
    return matching,closest_matches



# search to see if any part of the phrase appears in any titles
def inexact_matches(phrase):
    search_terms = phrase.lower().split(" ")
    too_common_words = ["the","a","an","is","on","for","you","my","i","to","me","up","and","are","with","your","by","part","of","pt","pt.","ep","ep."]
    search_words = []
    search_num = ""
    for word in search_terms:
        if word not in too_common_words and (len(word) > 2 or word.isnumeric() or word == "bi" or word == "ex"):
            search_words.append(word)
        if word.isnumeric():
            search_num = word

    all_matches, complete_matches, full_matches, best_matches, = [], [], [], []
    for audio in audio_choices:
        audio_name = audio.name().lower().replace("&","and")
        overlap = 0
        numeric_overlap = 0
        numMatch = False
        for word in search_words:
            if word in audio_name:
                overlap += 1
                if word.isnumeric():
                    numeric_overlap += 1
        if (search_num != "" and numeric_overlap > 0) or search_num == "":
            numMatch = True
        if (overlap - numeric_overlap) > 0 and numMatch:
            all_matches.append([audio, (overlap - numeric_overlap)])
        if overlap == len(search_words):
            complete_matches.append(audio)

    if len(complete_matches) != 0:
        complete_matches.sort(key = age_sort)

    if len(all_matches) != 0:
        full_matches = [entry[0] for entry in all_matches]
        full_matches.sort(key = age_sort)

        all_matches.sort(reverse = True, key = lambda l : l[-1])
        max_overlap = all_matches[0][1]
        best_matches = [entry[0] for entry in list(filter(lambda l: l[-1] == max_overlap, all_matches))]
        best_matches.sort(key = age_sort)

    return complete_matches, best_matches, full_matches



# search to see if any part of the phrase appears in any titles
def closest_match(phrase, choices):
    current_max = 0
    best_match = None
    for audio in choices:
        score = jaro.jaro_winkler_metric(audio.name().lower(), phrase)
        if score > current_max:
            current_max = score
            best_match = audio
    return best_match


# search for matching character names
def character_search(name):
    matching = []
    for audio in audio_choices:
        if name.lower() in audio.characters().lower():
            matching.append(audio)
    matching.sort(key = age_sort)
    return matching






# IMPORTING AIRTABLE DATA FROM API #

# this will update daily when the random audio of the day is chosen
def import_airtable_data():
    table = airtable_api.table('apprrNWlCwDHYj4wW', 'tblqwSpe5CdMuWHW6')
    all_audios = [Audio(entry) for entry in table.all()]

    allowed = []
    for audio in all_audios:
        if audio.allowed_choice():
            allowed.append(audio)

    return allowed

def import_tag_dictionary():
    table = airtable_api.table('appeb72XP6YJzGRyY', 'tbltF1MithqYynsdU')
    dictionary = dict()

    global sorted_tag_list

    for entry in table.all():
        fields = list(entry.items())[2][1]
        tag = fields["Tag"].strip()
        canonical = fields["Canonical Tag"].strip()
        dictionary[tag] = canonical
        if canonical not in sorted_tag_list:
            sorted_tag_list.append(canonical)

    return dictionary

def import_pairs():
    table = airtable_api.table('appeb72XP6YJzGRyY', 'tblmAslJSIAbQHIuI')

    dictionary = dict()
    specific_flags = dict()
    for entry in table.all():
        fields = list(entry.items())[2][1]
        specific_tag = "[" + fields["Specific Tag"].strip() + "]"
        general_tag = "[" + fields["General Tag"].strip() + "]"
        dictionary[specific_tag] = general_tag

        check = fields.get("Specific Tag Required?",False)
        if check:
            if general_tag in specific_flags:
                current = specific_flags[general_tag]
                specific_flags[general_tag] = current + [specific_tag]
            else:
                specific_flags[general_tag] = [specific_tag]

    return dictionary, specific_flags


def import_collections():
    table = airtable_api.table('appeb72XP6YJzGRyY', 'tblphntbN1NGnEpEr')
    collections = []

    for entry in table.all():
        fields = list(entry.items())[2][1]
        title = fields["Name"].strip()
        url = fields["URL"].strip()
        description = fields["Description"].strip()
        style = fields["Type"].strip()
        order = int(fields["Order"].strip())
        coll_data = [title,url,description,style,order]
        collections.append(coll_data)

    collections.sort(key = lambda c: c[-1])
    return collections

def write_data_lists():
    character_list = []
    writer_list = []
    for audio in audio_choices:
        if audio.characters() != '':
            for char in audio.characters().split(', '):
                character_list.append(char)
        if audio.writer() != '':
            writer_list.append(audio.writer()[14:])
    all_characters = sorted(set(character_list), key = lambda l: character_list.count(l))
    all_characters.reverse()
    all_writers = list(set(writer_list))

    all_tags = []
    table = airtable_api.table('appeb72XP6YJzGRyY', 'tbltF1MithqYynsdU')
    for entry in table.all():
        fields = list(entry.items())[2][1]
        all_tags.append(fields["Tag"].strip())

    all_collections = [coll[0] for coll in collections]
    return all_characters, all_tags, all_collections, all_writers


def get_dsp_audios(audios):
    dsp_audios = []
    for audio in audios: 
        if "darksideplayground" in audio.raw_link().lower() or "Emilia Rose" in audio.writer():
            dsp_audios.append(audio)
    return(dsp_audios)




# READING AND WRITING TO FILE #

# extract list from text file
def read_from_file(filename):
    f = open(filename)
    lines = f.read().splitlines()
    f.close()
    return lines

# save list to text file
def save_to_file(filename, list):
    padded = []
    for x in list:
        padded.append(x + "\n")
    f = open(filename,"w")
    for line in padded:
        f.write(line)
    f.close()
    return None

# DISCORD POST CHARACTER LIMIT

def msg_split(string, listname, embed = True):
    lines = string.split('\n')
    char_limit = 2000 - (20 + len(listname))
    message_strings = [""]
    index = 0
    for line in lines:
        if (len(message_strings[index]) + len(line)) > char_limit:
            index += 1
            message_strings.append(line + '\n')
        else:
            message_strings[index] += line + '\n'
    if embed: 
        embeds = []
        for i in range(len(message_strings)):
            title = listname + ", Part " + str(i+1) + " of " + str(len(message_strings))
            new_embed = discord.Embed(title = title, description = message_strings[i])
            embeds.append(new_embed)
        return embeds
    else:
        return message_strings

def active_member(userID):
    try:
        member = client.get_guild(GUILD).get_member(userID)
        patron_role = client.get_guild(GUILD).get_role(1154619473773465610)
        if patron_role in member.roles:
            return True
        else:
            return False
    except:
        return False

# DURATION FUNCTIONS

def duration_string(dur):
    components = dur.split(":")
    if len(components) == 2:
        components.insert(0,"0")
    hours, minutes, seconds = int(components[0]), int(components[1]), int(components[2])
    return 3600*hours + 60*minutes + seconds

def duration_seconds(sec):
    hours = math.floor(sec/3600)
    minutes = math.floor((sec % 3600)/60)
    seconds = (sec % 3600) % 60
    if hours != 0:
        hour_str = str(hours) + ":"
    else:
        hour_str = ""

    if minutes < 10:
        minute_str = "0" + str(minutes) + ":"
    else:
        minute_str = str(minutes) + ":"
    if seconds < 10:
        second_str = "0" + str(seconds)
    else:
        second_str = str(seconds)
    return hour_str + minute_str + second_str

def duration_days(sec):
    days = math.floor(sec/(3600*24))
    hours = math.floor((sec % (3600*24))/3600)
    minutes = math.floor(((sec % (3600*24)) % 3600)/60)
    seconds = ((sec % (3600*24)) % 3600) % 60
    weeks = math.floor(days/7)
    new_days = days
    string = ""

    if weeks == 1:
        string += str(weeks) + " week, "
        new_days = days % 7
    elif weeks > 1:
        string += str(weeks) + " weeks, "
        new_days = days % 7

    if new_days == 1:
        string += str(new_days) + " day, "
    else:
        string += str(new_days) + " days, "

    if hours == 1:
        string += str(hours) + " hour, "
    else: 
        string += str(hours) + " hours, "

    if minutes == 1:
        string += str(minutes) + " minute, and "
    else: 
        string += str(minutes) + " minutes, and "

    if seconds == 1:
        string += str(seconds) + " second"
    else: 
        string += str(seconds) + " seconds"

    return string













### BOT FUNCTIONS ###


# INITIALIZE BOT #


intents = discord.Intents.default()
intents.message_content = True
intents.members = True


client = discord.Client(intents=intents, activity = discord.CustomActivity(name = '🎧 ' + read_from_file(AUDIOS_FILENAME)[-1]))
tree = app_commands.CommandTree(client)




# LOGIN #

@client.event
async def on_ready():
    print(f'Logged in as {client.user}')



# STARTUP #

@client.event
async def setup_hook():
    print("setup hook running")
    await tree.sync()
    await tree.sync(guild = discord.Object(COMMAND_SERVER))
    print("command trees sync'ed")


    # import data from airtable
    global audio_choices, tag_dictionary, collections, sorted_tag_list, paired_tags, flagged
    sorted_tag_list = read_from_file(TAGS_FILENAME)
    audio_choices = import_airtable_data()
    tag_dictionary = import_tag_dictionary()
    collections = import_collections()
    paired_tags, flagged = import_pairs()
    print("data pulled from airtable")



    # import current state variable values
    global random_seed, good_girl, pet_count, edge_counter, cum_permission_ids, daily_audio, snack_requests, birthdays, twitch_time, live_time, event_times, gull_counter
    random_seed = ''.join(random.choices(string.ascii_uppercase+string.digits, k=8))
    good_girl = read_from_file(WINNERS_FILENAME)[-1]
    pet_count = int(read_from_file(COUNTER_FILENAME)[-1])
    gull_counter = int(read_from_file(GULL_FILENAME)[-1])
    edge_counter = 0
    cum_permission_ids = [int(value) for value in read_from_file(RECORD_FILENAME)]
    print(cum_permission_ids)
    currentdaily = read_from_file(AUDIOS_FILENAME)[-1]
    daily_audio = list(filter(lambda a: a.name() == currentdaily, audio_choices))[0]
    with open(REQUESTS_FILENAME, "r") as read_file:
        snack_requests = json.load(read_file)
    with open(BIRTHDAY_FILENAME, "r") as read_file:
        birthdays = json.load(read_file)
    with open(EVENTS_FILENAME, "r") as read_file:
         event_times = json.load(read_file)
    twitch_time = read_from_file(LIVETIMES_FILENAME)[1]
    live_time = read_from_file(LIVETIMES_FILENAME)[0]
    save_to_file(LIVETIMES_FILENAME,[live_time,twitch_time])

    global all_characters, all_tags, all_collections, all_writers, dsp_list
    all_characters, all_tags, all_collections, all_writers = write_data_lists()
    dsp_list = get_dsp_audios(audio_choices)


    global voice_note_links, pippin_ids
    voice_note_links = read_from_file(ARCHIVE_FILENAME)
    pippin_ids = read_from_file(PIPPIN_FILENAME)
    # global all_threads
    # all_threads = read_from_file(THREADS_FILENAME)
    global rerun_gg, rerun_daily, rerun_birthdays
    rerun_gg, rerun_daily, rerun_birthdays = False, False, False


    global role_dictionary
    role_ids = [1489739337020080248, 1489739431748567212, 1489739458633924639, 1489739481744674960, 1489739511448604802, 1489739535557591232]
    role_dictionary = dict()
    for index in range(0,6):
        role_dictionary[REMINDER_HOURS[index]] = role_ids[index]


    # set all daily tasks running
    if not run_daily_loops.is_running():
        if datetime.datetime.now().second > 15:
            print("waiting until top of the minute to start loop")
            await asyncio.sleep(62 - datetime.datetime.now().second)
        run_daily_loops.start()
        print("starting daily looping tasks")

    global taliya, vel
    taliya = await client.fetch_user(1169014359842885726)
    vel = await client.fetch_user(1089053035377999912)


    await taliya.send(f"Card Catalog bot restarted successfully at {datetime.datetime.now().strftime('%H:%M:%S')} local server time!")




## AUDIO SEARCH COMMANDS ##
# for second message, await interaction.followup.send() #


@tree.command(name = "randomaudio", description = "Chooses a random audio from the masterlist")
@app_commands.rename(taglist = "tags")
@app_commands.describe(taglist="any tags you would like the audio to have! use [] for multiple tags")
async def randomaudio(interaction, taglist: Optional[str] = None):
    await interaction.response.defer()
    if taglist is not None:
        tags = get_tags(taglist.lower().replace("’","'").strip())
        audio = random_audio(audio_choices,tags)
        string =  '] ['.join(tags)
        if audio is not None:
            # await interaction.followup.send(f"Here's a random audio tagged [{string}]!")
            await interaction.followup.send(embed=audio.discord_post())
        else:
            await interaction.followup.send("No audios tagged [" + string + "] were found")
    else:
        audio = random_audio(audio_choices)
        await interaction.followup.send(embed = audio.discord_post())
@randomaudio.autocomplete('taglist')
async def randomaudio_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    canonical_matches = [app_commands.Choice(name=opt, value=opt) for opt in sorted_tag_list if current.lower() in opt.lower()][:25]
    if len(canonical_matches) > 24:
        return canonical_matches
    else:
        partials = list(set([app_commands.Choice(name=tag_dictionary[opt], value=tag_dictionary[opt]) for opt in all_tags if current.lower() in opt.lower()][:25]))
        return list(set((partials + canonical_matches)))[:25]




@tree.command(name = "title", description = "Finds an audio by (part of) its title!")
@app_commands.rename(title_phrase = "title")
@app_commands.describe(title_phrase="any words or phrases from the audio's title that you remember")
@app_commands.describe(show_all="use this option if you want the bot to respond with every audio that partially matches your search phrase (this might be a lot of audios!)")
async def title(interaction, title_phrase: str, show_all: Optional[str] = "no"):
    await interaction.response.defer()
    phrase = title_phrase.lower().replace("’","'").replace('“','"').replace('”','"').replace("‘","'").replace("&","and").strip()
    if phrase[0] == '"' or phrase[0] == "'":
        phrase = phrase[1:-1]
    phrase = phrase.strip()

    matches = title_matches(phrase)
    check_id = "none"

    if len(matches) == 0:
        full_overlap_matches, best_matches, all_matches = inexact_matches(phrase)
        respondQ = False
        if len(full_overlap_matches) == 0: 
            if len(all_matches) == 0:
                await interaction.followup.send(f'No audios found with title including the phrase "{phrase}." Consider using a `/tag` search instead, as tags are often more descriptive than titles and make audios easier to find!')
            elif len(best_matches) == 1:
                check_id = best_matches[0].recordID()
                await interaction.followup.send(embed=best_matches[0].discord_post())
            else:
                respondQ = True
                if show_all == "yes" or len(best_matches) == len(all_matches):
                    response_matches = all_matches
                    response_title = "All Partially Matching Results"
                    optionTextQ = False

                elif len(best_matches) < len(all_matches):
                    response_matches = best_matches
                    response_title = "Best Partially Matching Results"
                    optionTextQ = True

            if respondQ:
                link_string = ""
                for i in list(range(len(response_matches))):
                    next = str(i+1) + ". [" + response_matches[i].name() + "](" + response_matches[i].link() + ")" + '\n'
                    link_string = link_string + next
                if optionTextQ:
                    link_string = link_string + f'*These are the closest matches found for your "{phrase}" search. Not the audio you were looking for? Redo the `/title` command search with the option "show_all" to see every audio that partially matches your query!*'
                try:
                    await interaction.followup.send(embed = discord.Embed(title = response_title,description=link_string))
                except:
                    match_embeds = msg_split(link_string,response_title)
                    await interaction.followup.send(embed = match_embeds[0])
                    if len(match_embeds) > 1:
                        for embed in match_embeds[1:]:
                            await interaction.channel.send(embed = embed)

        elif len(full_overlap_matches) == 1:
            check_id = full_overlap_matches[0].recordID()
            await interaction.followup.send(embed = full_overlap_matches[0].discord_post())
        else:
            link_string = ""
            for i in list(range(len(full_overlap_matches))):
                    next = str(i+1) + ". [" + full_overlap_matches[i].name() + "](" + full_overlap_matches[i].link() + ")" + '\n'
                    link_string = link_string + next
            try:
                await interaction.followup.send(embed = discord.Embed(title = "Matching Results",description=link_string))
            except:
                match_embeds = msg_split(link_string,"Matching Results")
                await interaction.followup.send(embed = match_embeds[0])
                if len(match_embeds) > 1:
                    for embed in match_embeds[1:]:
                        await interaction.channel.send(embed = embed)


    elif len(matches) == 1:
        check_id = matches[0].recordID()
        await interaction.followup.send(embed=matches[0].discord_post())

    else:
        count = len(matches)
        link_string = ""
        for i in list(range(count)):
            next = str(i+1) + ". [" + matches[i].name() + "](" + matches[i].link() + ")" + '\n'
            link_string = link_string + next

        matches_embed = discord.Embed(title = "Matching Results",description=link_string)
        try:
            await interaction.followup.send(embed = matches_embed)
        except:
            await interaction.followup.send("Too many results found to display without exceeding Discord character limit, please try again with a more specific search term.")
            return_all = False
            if return_all: 
                msg_list = msg_split(link_string, "Matching Results")
                for msg in msg_list:
                    await interaction.channel.send(embed = msg)

    if interaction.user.id == 1185405398883258369 and check_id == "recvWJsn8b3BPnSzG": 
        await interaction.followup.send("Back again, slut?")
    if interaction.user.id == 490759913757212672 and check_id == "recdatlFnyuOU1sze":
        await interaction.followup.send("You really are insatiable, aren't you, kitten.")
@title.autocomplete('show_all')
async def title_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    options = ["yes","no"]
    return [app_commands.Choice(name=opt, value=opt) for opt in options if current.lower() in opt.lower()]




@tree.command(name = "tag", description = "Searches for all audios with your chosen tag(s)")
@app_commands.rename(taglist = "tags")
@app_commands.describe(taglist="any tags you would like the audios to have! use [] for multiple tags")
async def tag(interaction, taglist: str):
    await interaction.response.defer()
    tags = get_tags(taglist.lower().replace("’","'").strip())

    matches = tagged_options(audio_choices,tags)
    matches.sort(key = age_sort)

    taglist = taglist.replace("][","] [").replace("]  [","] [")
    if taglist[0] == '[':
        tag_list = taglist[1:-1].split('] [')
    else:
        tag_list = [taglist]

    formatted = []
    for tag in tag_list:
        words = "".join([word[0].upper() + word[1:] + " " for word in tag.split()])
        formatted.append("[" + words.strip() +  "] ")
    tagstring = "".join(formatted)

    if len(matches) == 0:
        if "fourth wall break" in taglist.lower():
            await interaction.followup.send("Since some people prefer to be surprised by fourth wall breaks, rather than tagging them we've created a special column in the [masterlist](https://airtable.com/apprrNWlCwDHYj4wW/shrb4mT61rtxVW04M/tblqwSpe5CdMuWHW6/viwM1D86nvAQFsCMr) to mark which audios have fourth wall breaks. You can either toggle \"Fourth Wall Break?\" on under hidden fields, or filter by this field. This way, folks who prefer to avoid or be prepared for fourth wall breaks can check for them, and other folks can enjoy the surprise.")
        else:
            await interaction.followup.send("No audios tagged with " + tagstring.lower() + "found.")
    elif len(matches) == 1:
        await interaction.followup.send(embed=matches[0].discord_post())     
    else:
        link_string = ""
        for i in list(range(len(matches))):
            next = str(i+1) + ". [" + matches[i].name() + "](" + matches[i].link() + ")" + '\n'
            link_string = link_string + next

        matches_embed = discord.Embed(title = tagstring + "Audios",description=link_string)
        try:
            await interaction.followup.send(embed = matches_embed)
        except:
            msg_list = msg_split(link_string, tagstring + "Audios")
            if tag_list == ["breeding"]:
                if random.choice(range(2)) == 0:
                    gif = discord.File("media/whoomp_a.gif")
                else:
                    gif = discord.File("media/whoomp_b.gif")
                msg_list += [gif]
            
            await interaction.followup.send("Vel has too many audios tagged " + tagstring.lower() + "to display without exceeding the Discord character limit! You can limit results by adding another tag you enjoy, or find a random audio with the tag " + tagstring.lower() + "by using the `/randomaudio` command with the tag option! \n\nTo see a full list of all " + str(len(matches)) + " audios tagged " + tagstring.lower()[:-1] + ", press the button below (note, the result will be multiple messages long)!",view =  Button(response = msg_list))
@tag.autocomplete('taglist')
async def tag_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    canonical_matches = [app_commands.Choice(name=opt, value=opt) for opt in sorted_tag_list if current.lower() in opt.lower()][:25]
    if len(canonical_matches) > 24:
        return canonical_matches
    else:
        partials = list(set([app_commands.Choice(name=tag_dictionary[opt], value=tag_dictionary[opt]) for opt in all_tags if current.lower() in opt.lower()][:25]))
        return list(set((partials + canonical_matches)))[:25]



@tree.command(name = "character", description = "Lists all audios featuring a specific named character")
@app_commands.describe(character_name= "character name")
@app_commands.rename(character_name = "character")
async def character(interaction, character_name: str):
    await interaction.response.defer()
    name = character_name.strip()
    matches = character_search(name)

    if len(matches) == 0:
        await interaction.followup.send(f'No audios found with character named {name.capitalize()}.')
    elif len(matches) == 1:
        await interaction.followup.send(embed=matches[0].discord_post())     
    else:
        count = len(matches)
        link_string = ""
        for i in list(range(count)):
            next = str(i+1) + ". [" + matches[i].name() + "](" + matches[i].link() + ")" + '\n'
            link_string = link_string + next

        matches_embed = discord.Embed(title = name.capitalize() + " Audios",description=link_string)
        try:
            await interaction.followup.send(embed = matches_embed)
        except:
            match_embeds = msg_split(link_string,name.capitalize() + " Audios")
            await interaction.followup.send(embed = match_embeds[0])
            if len(match_embeds) > 1:
                for embed in match_embeds[1:]:
                    await interaction.channel.send(embed = embed)

        if name.lower() == "tex":
            await interaction.followup.send("Good luck, godspeed, and remember to hydrate, " + interaction.user.mention + "!")
@character.autocomplete('character_name')
async def character_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    # options = ["Tex", "Max", "Sam", "Derek", "Finn", "Malachi", "Alastair", "Arwen", "Jason", "Dean", "Isaac", "Mike", "Asher", "Monsieur Dumas", "Charles", "Kel"]
    options = all_characters
    return [app_commands.Choice(name=opt, value=opt) for opt in options if current.lower() in opt.lower()][:25]



@tree.command(name = "dsp", description = "Lists all audios Vel has posted to the DarkSidePlayground subreddit!")
async def dsp(interaction):
    await interaction.response.defer()
    dsp_list.sort(key = age_sort)

    await interaction.followup.send(content = "Here's a list of all the audios Vel has posted to [r/DarkSidePlayground](https://www.reddit.com/r/DarkSidePlayground/), a subreddit for content with darker/more intense themes and tags. **UPDATE: while DSP is down, please use /title on the individual audio you'd like to listen to for tag info.**" ,suppress_embeds = False)

    count = len(dsp_list)
    link_string = ""
    for i in list(range(count)):
        link_string = link_string + str(i+1) + ". [" + dsp_list[i].name() + "](" + dsp_list[i].link() + ")" + '\n'

    embeds = msg_split(link_string, "DarkSidePlayground Audios")
    await interaction.channel.send(embed = embeds[0])
    if len(embeds) > 1:
        for embed in embeds[1:]:
            await interaction.channel.send(embed = embed)




@tree.command(name = "scriptwriter", description = "Provides a list of all of Vel's script fill audios written by a specified writer.")
@app_commands.describe(writer = "name of the scriptwriter")
async def scriptwriter(interaction, writer: str):
    await interaction.response.defer()
    name = writer.lower().strip()
    matches = []

    if 'vel' in name and 'emilia' not in name:
        await interaction.followup.send("Too many results to display (every audio that isn't a script fill is original Vel improv!).")
    else: 
        for audio in audio_choices:
            if name in audio.writer().strip().lower():
                matches.append(audio)

        matches.sort(key = age_sort)

        if len(matches) == 0:
            await interaction.followup.send(f"No audios found written by {writer}.")
        elif len(matches) == 1:
            await interaction.followup.send(embed = matches[0].discord_post())
        else:
            count = len(matches)
            canonical_name = matches[0].writer()[14:]
            link_string = ""
            for i in list(range(count)):
                next = str(i+1) + ". [" + matches[i].name() + "](" + matches[i].link() + ")" + '\n'
                link_string = link_string + next

            matches_embed = discord.Embed(title = canonical_name + " Script Fills",description=link_string)
            await interaction.followup.send(embed = matches_embed)
@scriptwriter.autocomplete('writer')
async def character_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    return [app_commands.Choice(name=opt, value=opt) for opt in all_writers if current.lower() in opt.lower()][:25]



@tree.command(name = "collection", description = "Returns link to specified Patreon collection")
@app_commands.describe(name="name of the collection")
async def collection(interaction, name: str):
    await interaction.response.defer()
    collection = None
    match_collection = None
    for coll in collections:
        if name.strip().lower() == coll[0].strip().lower():
            collection = coll
            break
        elif name.strip().lower() in coll[0].strip().lower():
            match_collection = coll

    if collection is not None:
        coll_embed = discord.Embed(title = collection[0], url = collection[1], description = collection[2])
        await interaction.followup.send(embed = coll_embed)
    elif match_collection is not None:
        collection = match_collection
        coll_embed = discord.Embed(title = collection[0], url = collection[1], description = collection[2])
        await interaction.followup.send(embed = coll_embed)
    else:
        await interaction.followup.send("No matching collection found.")
@collection.autocomplete('name')
async def collection_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    options = all_collections
    return [app_commands.Choice(name=opt, value=opt) for opt in options if current.lower() in opt.lower()][:25]



@tree.command(name = "masterlist",description = "Sends a link to the masterlist of Vel's audios")
async def masterlist(interaction):
    await interaction.response.defer()
    embed = discord.Embed(title="Vel's Library Masterlist",
                       url="https://airtable.com/apprrNWlCwDHYj4wW/shrb4mT61rtxVW04M/tblqwSpe5CdMuWHW6/viwM1D86nvAQFsCMr",
                       description="Masterlist of all of Vel's audios!")
    await interaction.followup.send(embed=embed)




@tree.command(name = "photoshoots", description = "Links to Vel's photoshoot pics!")
async def photoshoots(interaction):
    await interaction.response.defer()
    image = discord.File("media/photoshootpreviewpic.jpg")
    image_url = "attachment://photoshootpreviewpic.jpg"

    # link_string = "Here are links to all of Vel's photoshoots!\n- [June 2025](https://www.patreon.com/posts/june-photoshoot-135185141)"
    # full_embed = discord.Embed(title = "Vel's Photoshoots <3", description = link_string, url = COLLECTION_URL_INSE)
    # full_embed.set_image(url=image_url)
    # await interaction.followup.send(file = image, embed=full_embed)


    embed = discord.Embed(title = "Vel's June Photoshoot <3", url = "https://www.patreon.com/posts/june-photoshoot-135185141", description = "You can see the pictures from Vel's photoshoot [here!](https://www.patreon.com/posts/june-photoshoot-135185141)")
    embed.set_image(url=image_url)
    await interaction.followup.send(file = image, embed=embed)

    # await interaction.followup.send("See the pictures from Vel's photoshoot [here!](https://www.patreon.com/posts/june-photoshoot-135185141)")




## VOICE NOTES ## 


@tree.command(name = "vn", description = "Chooses a random voice note that Vel has recorded!")
async def vn(interaction):
    await interaction.response.defer()
    link = random.choice(voice_note_links)
    await interaction.followup.send("Here's a random voice note! " + link)



@tree.command(name = "request", description = "Request tags for Vel to use when recording voice notes!")
@app_commands.describe(req = "any tags or ideas you'd like for a short voice note!")
@app_commands.rename(req = "request")
async def request(interaction, req: str):
    await interaction.response.defer()
    global snack_requests
    requests = req.replace("’","'").strip()
    user_id = interaction.user.id

    if len(req) > 2000:
        await interaction.followup.send('Request exceeds Discord character limit and cannot be saved. Please consider a shorter request!')
    else:
        not_found = True
        for entry in snack_requests:
            if entry[0] == user_id:
                entry.append(requests)
                not_found = False
                break 
        if not_found:
            snack_requests.append([user_id,requests])

        with open("snack-requests.json", "w") as outfile:
            outfile.write(json.dumps(snack_requests))
        await interaction.followup.send('Your snack request for "' + requests + '" has been saved! You can see all of your requests using the command `/myrequests`.')



@tree.command(name = "myrequests", description = "Lists your saved tag requests!")
async def myrequests(interaction):
    await interaction.response.defer()
    requests = None
    for entry in snack_requests:
        if entry[0] == interaction.user.id:
            requests = entry[1:]
            break

    if requests is not None: 
        req_string = "Your saved snack requests: "
        for k in range(0, len(requests)):
            req_string += "\n" + str(k + 1) + ". " + requests[k]
        req_string += "\nTo remove a request, send the command `/removerequest X`, where X is the number of the entry."
        try:
            await interaction.followup.send(req_string)
        except:
            msg_list = msg_split(req_string, "Request", False)
            for msg in msg_list:
                await interaction.followup.send(msg)
    else:
        await interaction.followup.send("You have no recorded snack requests! Use the command `/request` to add desired tags.")




@tree.command(name = "removerequest", description = "Remove a specific entry from your list of requests (use `/myrequests` to see them all)")
@app_commands.describe(remove_index = "the number of the entry you'd like to remove from your list of requests")
@app_commands.rename(remove_index = "number")
async def removerequest(interaction, remove_index: int):
    await interaction.response.defer()
    global snack_requests
    not_found = True
    for entry in snack_requests:
        if entry[0] == interaction.user.id:
            if remove_index > -1 + len(entry) or remove_index < 1:
                await interaction.followup.send(f"Request out of range; entry {remove_index} does not exist!")
                not_found=False
            else:
                deleted = entry[remove_index]
                if len(entry) == 2:
                    snack_requests.remove(entry)
                else:
                    del entry[remove_index]
                await interaction.followup.send("Your snack request for " + deleted + " has been removed.")
                not_found = False
            break
    if not_found:
        await interaction.followup.send("You have no saved requests to remove.")
            
    with open("snack-requests.json", "w") as outfile:
        outfile.write(json.dumps(snack_requests))



@tree.command(name = "randomrequest",description = "Chooses a random tag request for Vel!")
async def randomrequest(interaction):
    await interaction.response.defer()
    if interaction.user == vel:
        if len(snack_requests) == 0:
            await interaction.followup.send("There are no snack requests right now!")
        else:
            not_found = True
            while not_found:
                user_index = random.choice(range(len(snack_requests)))
                entry = snack_requests[user_index]

                if active_member(entry[0]):
                    request_index = random.choice(range(1,len(entry)))
                    user = client.get_guild(GUILD).get_member(entry[0])
                    await interaction.followup.send(f"From {user.mention} — {entry[request_index]}")
                    if len(entry) == 2:
                        del snack_requests[user_index]
                    else:
                        del snack_requests[user_index][request_index]
                    with open("snack-requests.json", "w") as outfile:
                        outfile.write(json.dumps(snack_requests))
                    not_found = False
                else:
                    # snack_requests.remove(entry)
                    # with open("snack-requests.json", "w") as outfile:
                    #     outfile.write(json.dumps(snack_requests))
                    not_found = True

    else:
        await interaction.followup.send("Only Vel can use the randomrequest command! Feel free to submit your own tags with `/request`.")






## INTRODUCTORY COMMANDS ##


@tree.command(name = "dm",description="Bot will send you a DM")
async def dm(interaction):
    await interaction.response.defer(ephemeral = True)

    # await interaction.followup.send("Deleting request for privacy...")
    # await interaction.delete_original_response()

    try:
        await interaction.user.send("Welcome to the library! This bot can help you explore Vel's vast collection of audios. Type / to see an interactive list of commands you can use with this bot to search the masterlist, find audios, and more! You can also send the command `/tutorial` to learn the basics. Always feel welcome to ask for help in the https://discord.com/channels/1148449914188218399/1248773338726400040 channel.")
        embed = discord.Embed(title="Vel's Library Masterlist",
                       url="https://airtable.com/apprrNWlCwDHYj4wW/shrb4mT61rtxVW04M/tblqwSpe5CdMuWHW6/viwM1D86nvAQFsCMr",
                       description="Masterlist of all of Vel's audios!")
        await interaction.user.send(embed=embed)
        await interaction.followup.send("DM sent!")
    except:
        await interaction.followup.send("The bot was unable to send you a DM. Please check that your DMs are open and try again! You can do this in user settings under 'Content and Social' if you scroll down to social permissions and enable direct messages from server members (which you can of course then toggle back off afterwards if you'd prefer your DMs closed).")



@tree.command(name = "basiccommands", description = "Lists some of the most useful basic commands")
async def basiccommands(interaction):
    await interaction.response.defer()
    commands = "Type / to see a menu of all the available commands! Some commonly used ones are listed here.\n- `/randomaudio` randomly chosen audio from the masterlist \n- `/randomaudio [some] [tags]` random audio with these desired tag(s) \n- `/title phrase` for list of audios with that phrase in title \n- `/tag [some] [tags]` for list of audios with those tags \n- `/character name` for list of audios featuring a specific named character \n- `/dm` bot will privately DM you the masterlist \n- `/masterlist` link to the masterlist \n- `/request` to suggest tags for Vel's voice notes \n- `/vn` for a random voice note \nNote: all commands have the same wording as before, now they just start with `/` instead of `!`."
    command_embed = discord.Embed(title = "Card Catalog Bot Basic Commands",description=commands)
    await interaction.followup.send(embed=command_embed)



@tree.command(name = "tutorial",description = "Teaches you to use the bot with a basic tutorial in your DMs!")
async def tutorial(interaction):
    if not isinstance(interaction.channel, discord.DMChannel):
        await interaction.response.defer(ephemeral = True)
        # await interaction.followup.send("Deleting request for privacy...")
        # await interaction.delete_original_response()
        await interaction.followup.send("Tutorial initiated in your DMs!")
        await interaction.user.send("The bot is primarily used to search through the masterlist of Vel's audios! If you don't know what you're in the mood for, send the command `/randomaudio` to have any of over four hundred audios chosen for you. Try it here: ")
    else:
        await interaction.response.defer()
        await interaction.followup.send("The bot is primarily used to search through the masterlist of Vel's audios! If you don't know what you're in the mood for, send the command `/randomaudio` to have any of over seven hundred audios chosen for you. Try it here: ")

    cont = True
    if cont:
        try:
            await client.wait_for('interaction',check = lambda m: m.command.name == "randomaudio", timeout = 600)
            await asyncio.sleep(0.5)
            cont = True
        except:
            await interaction.user.send("Tutorial automatically ended after ten minutes of inactivity. If you want to finish the tutorial, send `/tutorial` to start again.")
            cont = False

    if cont:
        await interaction.user.send("You can also specify tags that you'd like the random audio to have by using the command `/randomaudio` and using the optional field for tags. If you have multiple tags you'd like, make sure to separate them like this: `[tag one] [tag two]`. Try it here with one (or more!) of your favorite tags:")
        cont = False
        try:
            await client.wait_for('interaction',check = lambda m: m.command.name == "randomaudio", timeout = 600)
            await asyncio.sleep(6)
            cont = True
        except:
            await interaction.user.send("Tutorial automatically ended after ten minutes of inactivity. If you want to finish the tutorial, send `/tutorial` to start again.")
            cont = False

    if cont:
        await interaction.user.send("You can also get a list of **all** audios with the desired tags using the command `/tag`! Try searching for tag(s) you like (for example, [spanking] [praise]):")
        cont = False
        try:
            await client.wait_for('interaction',check = lambda m: m.command.name == "tag", timeout = 600)
            await asyncio.sleep(6)
            cont = True
        except:
            await interaction.user.send("Tutorial automatically ended after ten minutes of inactivity. If you want to finish the tutorial, send `/tutorial` to start again.")
            cont = False

    if cont:
        await interaction.user.send("Of course, you might already know which of Vel's audios you'd like to listen to! To get a link to a specific audio, all you need to know is part of the title. The bot will send a list of all audios that match your search. Vel has a lot of multi-part series, so this is great way to get a list of all audios in a specific series! Try using the command `/title` (for example, you could search for 'academic' or 'your needs are hot'):")
        cont = False
        try:
            await client.wait_for('interaction',check = lambda m: m.command.name == "title", timeout = 600)
            await asyncio.sleep(0.5)
            cont = True
        except:
            await interaction.user.send("Tutorial automatically ended after ten minutes of inactivity. If you want to finish the tutorial, send `/tutorial` to start again.")
            cont = False

    if cont:
        await interaction.user.send("You can also use `/character` to get a list of all audios featuring a specific named character. If you aren't familiar with any of Vel's characters yet, try Max or Sam:")
        cont = False
        try:
            await client.wait_for('interaction',check = lambda m: m.command.name == "character", timeout = 600)
            await asyncio.sleep(6)
            cont = True
        except:
            await interaction.user.send("Tutorial automatically ended after ten minutes of inactivity. If you want to finish the tutorial, send `/tutorial` to start again.")
            cont = False

    if cont:
        await interaction.user.send("Vel also records lots of voice notes as little audio 'snacks' for the discord to enjoy. To listen to a random horny voice note, send the command `/vn`:")
        cont = False
        try:
            await client.wait_for('interaction',check = lambda m: m.command.name == "vn", timeout = 600)
            await asyncio.sleep(0.5)
            cont = True
        except:
            await interaction.user.send("Tutorial automatically ended after ten minutes of inactivity. If you want to finish the tutorial, send `/tutorial` to start again.")
            cont = False

    if cont: 
        await interaction.user.send("You can even request voice notes featuring specific tags by suggesting them using the `/request` command! Whenever Vel wants to record a voice note, the bot picks a random request for him. Feel free to suggest your favorite horny tags!")
        await interaction.user.send("The bot also has lots of helpful information for all things Vel. For example, you can type `/masterlist` to get a link to the list of all of his audios, or `/socials` for links to all of Vel's accounts on various platforms online. There are also some commands just for fun that you'll often see people using in the https://discord.com/channels/1148449914188218399/1248773338726400040 channel, like sending the message `/praise` to be called a random nice petname! That's it for this tutorial, but you can always use `/basiccommands` for a summary of bot features, or type `/` to see a full list of commands and their descriptions. And as always, please feel welcome to ask any additional questions you have in the bot channel. Enjoy exploring the library!")




## INFORMATION COMMANDS ##

@tree.command(name = "allcollections", description = "List of links to all Patreon collections")
async def allcollections(interaction):
    await interaction.response.defer()
    series_link_string = ""
    theme_link_string = ""
    for entry in collections:
        if entry[3] == "Theme":
            next_coll = "- [" + entry[0] + "](" + entry[1] + ") \n"
            theme_link_string = theme_link_string + next_coll
        else:
            next_coll = "- [" + entry[0] + "](" + entry[1] + ") \n"
            series_link_string = series_link_string + next_coll
    theme_embed = discord.Embed(title = "Themed Patreon Collections",description=theme_link_string)
    series_embed = discord.Embed(title = "Monthly Series Patreon Collections",description=series_link_string)
    await interaction.followup.send(embed = theme_embed)
    await interaction.followup.send(embed = series_embed)



@tree.command(name = "daily", description = "The audio of the day!")
async def daily(interaction):
    await interaction.response.defer()
    await interaction.followup.send(embed=daily_audio.discord_post())



@tree.command(name = "goodgirl", description = "Information about the good girl of the day role")
async def goodgirl(interaction):
    await interaction.response.defer()
    await interaction.followup.send(f"To be eligible to be selected as the random good girl of the day, assign yourself the 'I wanna be a good girl role' in <id:customize>. Today's good girl is {good_girl}!")



@tree.command(name = "balatro", description = "Balatro seed of the day")
async def balatro(interaction):
    await interaction.response.defer()
    await interaction.followup.send(f"The Balatro seed of the day is: {random_seed}")



@tree.command(name = "schedule", description = "Vel's posting schedule")
async def schedule(interaction):
    await interaction.response.defer()
    schedule = "Sunday 4:30PM EST (<t:1742157000:t>): Private Library Release \n Monday 4:30PM EST (<t:1742243400:t>): Reddit GWA Release \n Wednesday 6:30PM EST (<t:1742423400:t>): Library Card Release \n Friday 6:30PM EST (<t:1742596200:t>): Book Club Release"
    schedule_embed = discord.Embed(title = "Vel's Posting Schedule",description=schedule)
    await interaction.followup.send(embed=schedule_embed)



@tree.command(name = "lives", description = "Information about live recordings!")
async def lives(interaction):
    await interaction.response.defer()
    await interaction.followup.send("Vel does live audio recordings here on discord in https://discord.com/channels/1148449914188218399/1194153449647001621 every weekend, typically Sundays at 7:30PM EST! The next scheduled live recording(s) will be on " + live_time + "!")



@tree.command(name = "stream", description = "Information about Vel's next twitch stream")
async def stream(interaction):
    # stream_info = "Vel will be streaming all week, come by, enjoy the streams, and help Vel reach twitch partner! \n<t:1750203000:F>: Taking Apart a Watch! \n<t:1750289400:F>: Obra Dinn Blind Playthrough \n<t:1750451400:F>: Taco Bell and AMA \n<t:1750530600:F>: Vel's Book Reading \n<t:1750617000:F>: Truck Sim and Y'Appalachian"

    # stream_embed = discord.Embed(title = "Vel's Livestreams", description = stream_info, url = "https://www.twitch.tv/velslibrary")
    # file = discord.File("schedule.webp", filename="schedule.webp")
    # await interaction.followup.send(file = file, embed=stream_embed)
    await interaction.response.defer()
    # stream_info = 'Vel streams live every weekend on [Twitch](https://www.twitch.tv/velslibrary). The next stream(s) will be ' + twitch_time + '!'
    stream_info = "Vel's Twitch streams are currently on hiatus."
    stream_embed = discord.Embed(title = "Vel's Livestreams", description = stream_info, url = "https://www.twitch.tv/velslibrary")
    await interaction.followup.send(embed = stream_embed)


@tree.command(name = "merch", description = "Information about Vel's merch!")
async def merch(interaction):
    await interaction.response.defer()
    # merch_info = "Merch is now live for patrons to purchase! This is a special collection with art by our very own Teddy! Merch drops are seasonal, so this is your only chance to get these items."
    merch_info = "Merch drops are seasonal, and currently the library does not have any merch available — look forward to the next merch drop later this year!"
    merch_embed = discord.Embed(title = "Vel's Library Merch", description = merch_info, url = "https://velslibrary.com")
    await interaction.followup.send(embed = merch_embed)



@tree.command(name = "socials", description = "Links to Vel's social media accounts")
async def socials(interaction):
    await interaction.response.defer()
    # \n- [Ko-fi](https://ko-fi.com/velslibrary) 
    links = "- [Twitter](https://x.com/VelsLibrary) \n- [Reddit](https://www.reddit.com/user/VelsLibrary/) \n- [Twitch](https://www.twitch.tv/velslibrary) \n- [Pornhub](https://www.pornhub.com/model/velslibrary) \n- [Youtube](https://www.youtube.com/@VelsLibrary) \n- [TikTok](https://www.tiktok.com/@vels.library) \n- [Instagram](https://www.instagram.com/velslibrary/) \n- [Throne](https://throne.com/velslibrary) \n- [Quinn](https://www.tryquinn.com/creators/vels-library)"
    link_embed = discord.Embed(title = "Vel's Social Media",description=links)
    await interaction.followup.send(embed=link_embed)



@tree.command(name = "allcharacters", description = "List of Vel's named characters")
async def allcharacters(interaction):
    await interaction.response.defer()
    # character_list = []
    # for audio in audio_choices:
    #     if audio.characters() != '':
    #         for char in audio.characters().split(', '):
    #             character_list.append(char)
    # characters = list(set(character_list))
    char_string = ''
    for char in all_characters:
        char_string = char_string + char + ", "
    await interaction.followup.send('Named characters: ' + char_string[:-2])



# @tree.command(name = "bingo", description = "Server bingo card!")
# async def bingo(interaction):
#     await interaction.response.defer()
#     bingo_info = "Vel's Library discord server bingo! If you win, let Teacups know."
#     bingo_embed = discord.Embed(title = "Server Bingo", description = bingo_info, url = "https://www.bingocardcreator.com/game/29103/")
#     await interaction.followup.send(embed = bingo_embed)



@tree.command(name = "books", description = "Community-made list of book recommendations!")
async def books(interaction):
    await interaction.response.defer()
    books_info = "Running list of book recommendations maintained by Del and Quin! Feel free to recommend your favorites using the forms available here: https://discord.com/channels/1148449914188218399/1185454347555983421/1405321524428279990!"
    books_embed = discord.Embed(title = "Server Book Recommendations", description = books_info, url = "https://airtable.com/app2hy65VVe9BEVXi/shroKKK0IJ0ly0ZgQ")
    await interaction.followup.send(embed = books_embed)



@tree.command(name = "threads", description = "List of current Discord threads")
async def threads(interaction):
    await interaction.response.defer()
    await interaction.followup.send("Here's a list of all the active threads in the server!")
    await list_threads(interaction.channel)

async def list_threads(channel):
    threads = await client.get_guild(GUILD).active_threads()
    link_string = ""
    for thread in threads:
        perms = thread.permissions_for(client.get_guild(GUILD).get_role(1154619473773465610))
        if perms.send_messages and not thread.locked and not thread.is_private():
            link_string = link_string + "- " + thread.jump_url + "\n"
    msg_list = msg_split(link_string, "Matching Results", False)
    for msg in msg_list:
        await channel.send(msg)

# async def list_threads(channel):
#     link_string = ""
#     for url in all_threads:
#         link_string = link_string + "- " + url + "\n"
#     msg_list = msg_split(link_string, "Matching Results", False)
#     for msg in msg_list:
#         await channel.send(msg)






@tree.command(name = "rules", description = "Rules and etiquette for live recordings!")
async def rules(interaction):
    await interaction.response.defer()
    # await interaction.followup.send("The server rules for the library can be found at " + client.get_guild(GUILD).rules_channel.jump_url + ". For more information, see the resources available in the <id:guide>!")
    rules_string = "Rules, etiquette, and info for live audio recordings! \n- He's recording porn, and while it's okay if you'd like to \"play along\"/\"roleplay\"/\"follow along\" with the audio, please don't tell us what you're doing when you're playing. \n- Please be conscientious of your behavior to make things easier on our mods — the live chat moves very fast which makes it difficult to moderate, so everyone's cooperation with the server rules and the additional rules/etiquette outlined here is greatly appreciated!  \n- If you see someone else violating these rules or any broader server rules during the live, please submit a ticket using the https://discord.com/channels/1148449914188218399/1192558831222411294 with a link to the chat message(s) in question so we can handle it! \n- After the live, all chatter, memes, and spoilers about unreleased audios (so anything recorded during live that hasn't been posted to Patreon/Reddit/Quinn yet) is restricted to the https://discord.com/channels/1148449914188218399/1274877049118396416 channel to avoid spoiling the audios for folks who didn't attend the live recording! \n- Every audio Vel records during these lives is improv unless otherwise noted! \nAll server rules (which you can read/review at any time in https://discord.com/channels/1148449914188218399/1374549206286733322) of course still apply during lives in addition to the extra guidelines laid out here. For more information about the server rules, see the resources available in the <id:guide>!"
    await interaction.followup.send(rules_string)


@tree.command(name = "roles", description = "Sends a link to the page where you can customize your roles (only works in the server, not in DMs).")
async def roles(interaction):
    await interaction.response.defer(ephemeral = True)
    if isinstance(interaction.channel,discord.DMChannel):
        await interaction.followup.send("Due to Discord limitations, you can't link to the role customization page in DMs. Use this command in https://discord.com/channels/1148449914188218399/1248773338726400040 instead (it won't be visible to anyone else).")
    else:
        await interaction.followup.send("You can customize your roles here: <id:customize>.")


@tree.command(name = "troubleshoot",description = "Advice for if you can't hear Vel during a live recording!")
async def troubleshoot(interaction):
    await interaction.response.defer()
    help_message = "Can't hear Vel during a live but others can? Try these steps: \n\n- Make sure you're not deafened on Discord. \n- Check your computer or phone’s sound and headphone settings. \n- Check your computer’s Discord sound settings and make sure Discord isn’t muted or set to a low volume in your system volume mixer. \n- In Discord, go to Settings > Voice & Video and confirm the correct speaker device is selected. \n- Make sure Vel isn’t muted in https://discord.com/channels/1148449914188218399/1194153449647001621. On desktop Discord, right-click Vel’s name while he’s live to check or adjust his volume. Don't worry, this won't affect his volume for other people, just you! \n- Leave the live stream, fully close Discord, reopen it, and rejoin the live. \n- Restart your computer or phone. \n\nIf none of these steps work, the issue is most likely on Discord’s side. You can also reference [Discord's Voice and Video Troubleshooting Guide.](https://support.discord.com/hc/en-us/articles/360045138471-Discord-Voice-and-Video-Troubleshooting-Guide)"
    await interaction.followup.send(help_message)



@tree.command(name = "time", description = "Converts a time in eastern timezone to your own using a universal timestamp!")
@app_commands.rename(t = "time")
@app_commands.describe(t = "time in ET (example: 7:30 PM)")
async def time(interaction, t: str):
    await interaction.response.defer()
    cut = t.lower()
    end_index = max(cut.find("am"), cut.find("pm"))
    if end_index == -1:
        await interaction.followup.send("Please try again and specify AM or PM.")
    else: 
        isAM = cut[end_index:(end_index+2)] == "am"

        time_string = cut[:end_index].strip()
        split = time_string.partition(":")

        try:
            if len(split[2]) != 0:
                hour, minute = int(split[0]), int(split[2])
            else:
                hour, minute = int(split[0]), 0

            if hour == 12:
                hour = 0

            if isAM:
                utc_hour = hour + 5
            else:
                utc_hour = hour + 5 + 12

            now = datetime.datetime.now(datetime.UTC)
            if utc_hour < 24:
                utc_time = datetime.datetime(now.year, now.month, now.day, utc_hour, minute)
            else:
                utc_time = datetime.datetime(now.year, now.month, now.day + 1, utc_hour % 24, minute)

            epoch_time = calendar.timegm(utc_time.timetuple())
            timestamp = "<t:" + str(epoch_time) + ":t>"
            await interaction.followup.send(timestamp)
        except:
            await interaction.followup.send("Please try again and specify a numerical time.")




## SILLY FUN COMMANDS ##

@tree.command(name = "goodnight", description = "Say good night to the bot!")
async def goodnight(interaction):
    await interaction.response.defer()
    tag_choices = ['mdom', 'creampies', 'oral', 'praise', 'rambles', 'degradation', 'breeding', 'cuckolding', 'spanking', 'fingering', 'blowjobs', 'msub', 'cheating', 'overstim',  'edging', 'body worship', 'bondage', 'strangers to lovers', 'friends to lovers', 'enemies to lovers','toys', 'demons','spitting', 'condescension','grinding', 'bodywriting', 'Daddy kink', 'deepthroating', 'nipple play', 'begging', 'standing sex', 'hands-free orgasms', 'mirror play', 'hypno', 'brat taming', 'petplay', 'choking', 'exhibitionism', 'objectification', 'pregnant sex', 'somno','facesitting', 'marking', 'cumplay','forced orgasms','denial','titjobs', 'cum on tits','werewolves','vampires']
    bedge = " <:Bedge:1191310903208050839>"
    await interaction.followup.send("Good night " + interaction.user.display_name + "! Sweet dreams, try not to think about " + random.choice(tag_choices) + bedge)



@tree.command(name = "pet", description = "Pet the bot!")
async def pet(interaction):
    await interaction.response.defer()
    global pet_count
    pet_count += 1
    save_to_file(COUNTER_FILENAME, [str(pet_count)])

    if interaction.user == vel:
        await interaction.followup.send("Thank you, Daddy!")
    else:
        if not isinstance(interaction.channel, discord.DMChannel):
            await interaction.followup.send(f"The bot has been pet {pet_count} times!")
        else:
            await interaction.followup.send(f"Thank you! :smiling_face_with_3_hearts: The bot has been pet {pet_count} times!")

    if pet_count == 69:
        await interaction.followup.send("What? Are you really so horny that you thought there would be some special message for 69? Sluts like you are so predictable, you know. So needy and desperate and completely at the mercy of your pathetic fucking cunt. But you like being that way, don't you? Silly whore.")



@tree.command(name = "degrade", description = "You know what you are.")
async def degrade(interaction):
    await interaction.response.defer()
    adjectives = ["desperate","pretty","depraved","pathetic","needy","worthless","eager","dirty"]
    nouns = ["whore","slut","cunt","set of holes","cumslut","fucktoy","cumrag","cumdump","cocksleeve", "hole"]
    if random.choice(range(1000)) < 3:
        whose = "Vel's "
    elif random.choice(range(5)) == 0:
        whose = "Daddy's "
    else:
        whose = ""
    response = whose + random.choice(adjectives) + " " + random.choice(nouns) + "."
    await interaction.followup.send("deg ||" + response + "||")



@tree.command(name = "praise", description = "The bot will call you a nice name!")
async def praise(interaction):
    await interaction.response.defer()
    adjectives = ["perfect","pretty","beautiful","darling","sweet"]
    nouns = ["angel","bunny","pet","princess","toy","doll","kitten","flower","puppy", "sunshine"]

    if random.choice(range(1000)) < 3:
        whose = "Vel's "
    elif random.choice(range(5)) == 0:
        whose = "Daddy's "
    else:
        whose = ""

    TORA_ID = 208091268897701898
    if interaction.user.id == TORA_ID:
        response = whose + random.choice(adjectives) + " kitten!"
    else:
        response = whose + random.choice(adjectives) + " " + random.choice(nouns) + "!"
    await interaction.followup.send(response)



@tree.command(name = "edge", description = "Torture the bot")
async def edge(interaction):
    await interaction.response.defer()
    global edge_counter
    edge_counter += 1
    if edge_counter == 1:
        await interaction.followup.send(f"I've been edged 1 time. May I please cum?")
    else:
        await interaction.followup.send(f"I've been edged {edge_counter} times. May I please cum?")



@tree.command(name = "cum", description = "Make the bot cum!")
async def cum(interaction):
    await interaction.response.defer()
    global edge_counter
    mod_ids = [1169014359842885726, 1089053035377999912, 1082532069420314687,1262940885251784785, 1307772265517023454, 619414762572349440, 98246610651201536]
    
    if interaction.user.id in mod_ids or interaction.user.id in cum_permission_ids:
        edge_counter = 0
        if interaction.user == vel:
            await interaction.followup.send("Thank you, Daddy!")
        else:
            await interaction.followup.send("Thank you!")
    else:
        responses = ["no u","Silence, sub.","Daddy didn't give me permission yet.", "I don't answer to you.","You'd really like that, wouldn't you?","Nice try.","Make me.","It's adorable that you thought that would work.","How about you cum for me instead, baby?","I'm not allowed to cum yet :pleading_face:","I'm trying :pensive:","It's okay, I'm a good girl, I can take a little more!","But I wanna be good for Daddy!","You're not my real dom!","I would, but the magnetic charging cable keeps falling off my vibrator :cry:","Try again, but this time, say it like you believe it."]
        weights = [1 for k in range(len(responses)-1)]
        weights.insert(0,6)
        response = random.choices(responses,weights = weights, k = 1)[0]
        await interaction.followup.send(response)
        if response == "no u":
            options = []
            for audio in audio_choices:
                if 'sfw' not in audio.tags() and 'behind the scenes' not in audio.tags():
                    options.append(audio)
            audio =random_audio(options)
            await interaction.followup.send(embed=audio.discord_post())



@tree.command(name = "apple", description = "okay slut")
async def apple(interaction):
    await interaction.response.defer()
    await interaction.followup.send("follow [Vel's instagram](https://www.instagram.com/reel/DB7U4JtSd1D/) for more! (update: a second apple video has hit the library https://discord.com/channels/1148449914188218399/1194499430410371173/1440536316201664663)")



@tree.command(name = "shirt", description = "lmao have fun whore")
async def shirt(interaction):
    await interaction.response.defer()
    await interaction.followup.send("https://discord.com/channels/1148449914188218399/1194499430410371173/1316244852589072426")




@tree.command(name = "kiss", description = "Give the bot a kiss")
async def kiss(interaction):
    await interaction.response.defer()
    emotes = ["<:pleadingtaco:1263609449269170268>",":blush:",":pleading_face:","<:kermitLove:1246529876429770804>",":face_holding_back_tears:","<:peepoCozy:1292518730286370896>"]
    await interaction.followup.send("Thank you " + random.choice(emotes))



@tree.command(name = "hug", description = "Give the bot a hug")
async def hug(interaction):
    await interaction.response.defer()
    emotes = ["<:pleadingtaco:1263609449269170268>",":blush:",":pleading_face:","<:kermitLove:1246529876429770804>",":face_holding_back_tears:","<:peepoCozy:1292518730286370896>"]
    await interaction.followup.send("Thank you " + random.choice(emotes))



@tree.command(name = "treat", description = "Give the bot a treat!")
@app_commands.rename(t = "treat")
@app_commands.describe(t = "what you'd like to give to the bot!")
async def treat(interaction, t: str):
    await interaction.response.defer()
    treat = t.strip()

    # if len(treat) == 0:
    #     await interaction.followup.send("Thank you for the treat!")
    if treat == "apple":
        await interaction.followup.send("Thank you for [the apple](https://www.instagram.com/reel/DB7U4JtSd1D/) :flushed:")
    else:
        await interaction.followup.send("Thank you for the delicious " + treat + "!")
        gifs = ["https://tenor.com/view/disney-winnie-the-pooh-hungry-food-gif-5184412","https://tenor.com/view/backpack-tasty-om-nom-nom-nom-nom-nom-nom-gif-14079761641419048939","https://tenor.com/view/sesame-street-cookie-monster-eats-your-art-eating-muppet-crazy-eyes-gif-1461380403278441959","https://tenor.com/view/food-patrick-patrick-the-starfish-chewing-chew-gif-15740791","https://tenor.com/view/ratatouille-cheese-strawberry-taste-good-gif-3301886","https://tenor.com/view/rat-nbrchristy-gif-13853993","https://tenor.com/view/fatty-moustache-po-kung-fu-panda-noodles-gif-4255994","https://tenor.com/view/kawaii-anime-pokemon-eating-food-gif-21164096","https://tenor.com/view/munchlax-pokemon-food-eat-eating-gif-18413064"]
        await interaction.followup.send(random.choice(gifs))

@tree.command(name = "hydrate", description = "Remind folks to hydrate!")
@app_commands.describe(victim = "@ whomever you'd like the bot to remind")
@app_commands.describe(nom = "include a reminder to eat?")
async def hydrate(interaction, victim: Optional[str] = "", nom: Optional[str] = "no"):
    await interaction.response.defer()
    random_num = random.choice(range(0,6))
    msg1 = client.get_channel(1158145318781714493).get_partial_message(1187442200980766940)
    msg2 = client.get_channel(1194499430410371173).get_partial_message(1475573285046583336)
    esnupi = "https://encrypted-tbn0.gstatic.com/images?q=tbn:ANd9GcQw4dIe87tpv0gK-1hTrDZHPYLowAY-uYj3FCLOKJwZNH6mb3YE9xzGCYGKv2YHTY-d6LM&usqp=CAU"
    image = discord.File("media/esnupi.jpg")

    if len(victim) == 0:
        if nom == "yes":
            await interaction.followup.send(content = "Remember to hydrate and have something to eat, everyone! https://www.kkinstagram.com/reel/DY0OmO_kjNY/")
        elif random_num == 0:
            await interaction.followup.send(content = "Remember to hydrate, everyone!", file = image)
        elif random_num == 1:
            try:
                await msg1.forward(interaction.channel)
                await interaction.followup.send("Remember to hydrate, everyone!")
            except:
                await interaction.followup.send(f"Remember to hydrate, everyone! {msg1.jump_url}")
        elif random_num == 2:
            try:
                await msg2.forward(interaction.channel)
                await interaction.followup.send("Remember to hydrate, everyone!")
            except:
                await interaction.followup.send(f"Remember to hydrate, everyone! {msg2.jump_url}")
        else:
            await interaction.followup.send("Remember to hydrate, everyone!")
    else:
        if nom == "yes":
            await interaction.followup.send(content = f"Remember to hydrate and have something to eat, {victim}! https://www.kkinstagram.com/reel/DY0OmO_kjNY/")
        elif random_num == 0:
            await interaction.followup.send(content = f"Reminder to be a good girl and drink some water, {victim}!", file = image)
        elif random_num == 1:
            try:
                await msg1.forward(interaction.channel)
                await interaction.followup.send(f"Reminder to be a good girl and drink some water, {victim}!")
            except:
                await interaction.followup.send(f"Reminder to be a good girl and drink some water, {victim}! {msg1.jump_url}")
        elif random_num == 2:
            try:
                await msg2.forward(interaction.channel)
                await interaction.followup.send(f"Reminder to be a good girl and drink some water, {victim}!")
            except:
                await interaction.followup.send(f"Reminder to be a good girl and drink some water, {victim}! {msg2.jump_url}")
        else:
            await interaction.followup.send(f"Reminder to be a good girl and drink some water, {victim}!")
@hydrate.autocomplete('nom')
async def hydrate_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    options = ["yes","no"]
    return [app_commands.Choice(name=opt, value=opt) for opt in options if current.lower() in opt.lower()]



@tree.command(name = "count", description = "Returns the number of audios Vel has made so far!")
async def count(interaction):
    await interaction.response.defer()

    dur_seconds = 0
    for audio in audio_choices:
        dur_seconds += audio.duration()

    await interaction.followup.send(f"Vel has made {len(audio_choices) + 2} audios! Listening to all of them would take {duration_days(dur_seconds)}.")
    await interaction.channel.send("https://tenor.com/view/sesame-street-the-count-the-count-sesame-street-laughing-laugh-gif-15452219526891068818")


@tree.command(name = "birthday", description = "Save your birthday with the bot!")
@app_commands.describe(month = "The number of the month of your birthday (Jan = 1, ..., Dec = 12)")
@app_commands.describe(day = "The day of your birthday")
async def birthday(interaction, month: int, day: int):
    await interaction.response.defer()
    global birthdays
    user_id = interaction.user.id
    for entry in birthdays:
        if entry[0] == user_id:
            birthdays.remove(entry)
    birthdays.append([user_id,month,day])
    month_names  = ["invalid","January","February","March","April","May","June","July","August","September","October","November","December"]
    with open(BIRTHDAY_FILENAME, "w") as outfile:
        outfile.write(json.dumps(birthdays))
    try: 
        await interaction.followup.send(f"Your birthday has been saved with the bot as {month_names[month]} {day}!")
    except:
        await interaction.followup.send("Month out of range. Please try again and make sure you are entering the month first, then the day!")


@tree.command(name = "birthdayremove", description = "Remove your birthday from the bot's list.")
async def birthdayremove(interaction):
    await interaction.response.defer()
    global birthdays
    user_id = interaction.user.id
    for entry in birthdays:
        if entry[0] == user_id:
            birthdays.remove(entry)
    with open(BIRTHDAY_FILENAME, "w") as outfile:
        outfile.write(json.dumps(birthdays))
    await interaction.followup.send("Your birthday has been removed.")


@tree.command(name = "reminders", description = "Sign up for reminders with the bot!")
async def reminders(interaction):
    await interaction.response.defer()
    info_string = "You can sign up for daily reminder notifications by assigning yourself roles in <id:customize>. The times are listed there in ET, but you can see here how those translate to your local timezone! \n- :regional_indicator_a: for reminders at midnight ET (<t:1775275200:t>) \n- :regional_indicator_b: for reminders at at  4 AM ET (<t:1775203200:t>) \n- :regional_indicator_c: for reminders at at 8 AM ET (<t:1775217600:t>) \n- :regional_indicator_d: for reminders at at noon ET (<t:1775232000:t>) \n- :regional_indicator_e: for reminders at at 4 PM ET (<t:1775246400:t>) \n- :regional_indicator_f: for reminders at at 8 PM ET (<t:1775260800:t>) \nNote that you may choose multiple options if you wish! You can opt-out of these notifications at any time by simply de-selecting the option(s) on that same page."
    await interaction.followup.send(info_string)



@tree.command(name = "tierlist", description = "Links to Vel's official tier list of all his audios!")
async def tierlist(interaction):
    await interaction.response.defer()
    image = discord.File("media/just_the_top.webp")
    embed = discord.Embed(title = "Vel's Library Full Audio Tierlist!", url = "https://tiermaker.com/create/vels-library-audio-tierlist-18367623-2", description = "You can see Vel's full official tier list of all his audios here! https://discord.com/channels/1148449914188218399/1194499430410371173/1391176460781359224 This was done live on twitch stream (use `/stream` for  more details on how to join us next time). If you'd like to do your own tierlist, you can [make your own here](https://tiermaker.com/create/vels-library-audio-tierlist-18367623-2), courtesy of Kayla!")
    embed.set_image(url="attachment://just_the_top.webp")
    await interaction.followup.send(file = image, embed=embed)



@tree.command(name = "eventcalendar", description = "This month's calendar of events!")
async def eventcalendar(interaction):
    await interaction.response.defer()
    # image = discord.File("media/current_calendar.webp")
    # await interaction.followup.send("Upcoming calendar of server events! See the Events tab and https://discord.com/channels/1148449914188218399/1153466557524082771 for further details.", file = image)
    calendar_link = "https://airtable.com/appO5J7hjABFXRDRS/shrXNG3vm9R4A7qVO"
    await interaction.followup.send(content = f"You can find the calendar of server events [here!]({calendar_link}) Event start times are automatically displayed in your local timezone.", suppress_embeds = True)


@tree.command(name = "eventsuggestions", description = "Link to submit event suggestions!")
async def eventcalendar(interaction):
    await interaction.response.defer()
    await interaction.followup.send(content = "If you have an idea for a server event, please submit it using [the form here](https://airtable.com/apptzc73zzoFe9gC3/pagvo758WcIU3LpYB/form) and our mods will be in touch about making it happen!", suppress_embeds = True)


@tree.command(name = "pippin", description = "Forwards a random pipture of Vel's cat Pippin!")
async def pippin(interaction):
    await interaction.response.defer()
    url = random.choice(pippin_ids)
    await interaction.followup.send(f"Here's a random picture of Pippin! {url}")



@tree.command(name = "toy", description = "fuckboy fucktoy fucks fuck toy. more at eleven")
@app_commands.describe(victim = "@ whomever you'd like the bot to target")
async def toy(interaction, victim: Optional[str] = ""):
    await interaction.response.defer()
    video_ids = ["1296562227553370183", "1296561480984035389", "1368418159857766431", "1368418333224996917"]
    if len(victim) != 0:
        link_list = f"Have fun, {victim}! <:Smile:1325629637799182357>"
        for msg in video_ids:
            link_list += "\n" + client.get_channel(ABYSS).get_partial_message(int(msg)).jump_url
        await interaction.followup.send(link_list)
    else:
        link = client.get_channel(ABYSS).get_partial_message(int(random.choice(video_ids))).jump_url
        if isinstance(interaction.channel, discord.DMChannel):
            await interaction.followup.send(f"Have fun <:Smile:1325629637799182357> {link}")
        else:
            await interaction.followup.send(f"{link} \n-# You do know he can see this, right? <:Smile:1325629637799182357>")



@tree.command(name = "gull", description = "Gull his abode!")
async def gull(interaction):
    await interaction.response.defer()

    global gull_counter
    gull_counter += 1
    save_to_file(GULL_FILENAME, [str(gull_counter)])

    await interaction.followup.send(content = f"{interaction.user.display_name} has sent another gull! There are now {gull_counter} gulls in Vel's abode.", file = discord.File("media/gull.png"))

    if gull_counter == 100: 
        await interaction.channel.send("Vel’s abode now contains a - combined and condensed - gull volume of ~10.6 cubic meters (or roughly the volume of two ovens)! (Gull facts by Mollie!)")
    if gull_counter == 249: 
        await interaction.channel.send("There is approximately 13.5meters of gull beak in Vel’s abode. That’s about the length of an adult grey whale or city bus. That’s a lotta squawking. (Gull facts by Mollie!)")
    if gull_counter == 300: 
        await interaction.channel.send("If all the gulls in Vel’s home spread their wings and stood in a line, it would stretch for a quarter mile. (Gull facts by Mollie!)")
    if gull_counter == 331: 
        await interaction.channel.send("If all the gulls in Vel’s abode molted at once, they would produce a pile of just over *2 million* feathers. I hope he can still bust under these conditions. (Gull facts by Mollie!)")
    if gull_counter == 386: 
        await interaction.channel.send("The horde of gulls needs to be appeased with almost 9,000 flatfish daily. Consider getting something from his throne because the man is supporting a whole flock of our retaliatory violence! (Gull facts by Mollie!)")
    if gull_counter == 400: 
        await interaction.channel.send("All the gulls in Vel’s abode weigh about the same as an adult Labrador retriever standing on the back of an adult female *grizzly bear*. (Gull facts by Mollie!)")

    if gull_counter == 512:
            await interaction.channel.send("There is approximately half a metric ton of gull in Vel’s abode. Please consult a structural engineer before adding any more retaliatory violence. (Gull facts by Mollie!)")

    if gull_counter == 531:
            await interaction.channel.send("Vel’s abode now contains 1,062 little gull feet. If everyone wore shoes, that would be 531 pairs. Probably none of them wiped their feet before coming inside. (Gull facts by Mollie!)")

    if gull_counter == 555:
            await interaction.channel.send("There are now approximately 30 meters of gull beak in Vel’s home. That’s enough beak to reach from one end of a basketball court to the other. Every centimeter has something to complain about. (Gull facts by Mollie!)")

    if gull_counter == 600:
            await interaction.channel.send("If all the gulls in Vel’s abode spread their wings and stood in a line, they would stretch for about half a mile. Unfortunately, they have chosen to be in his kitchen instead. (Gull facts by Mollie!)")

    if gull_counter == 625:
            await interaction.channel.send("If each gull in Vel’s abode stole just one fry, he would lose 625 fries. At a rate of one theft per minute, that’s over 10 hours of uninterrupted potato crime to add to his roster. (Gull facts by Mollie!)")

    if gull_counter == 666:
            await interaction.channel.send("Vel’s abode now contains 666 gulls and approximately 4 million feathers. If it wasn't cultural appropriation he could make bank off of custom dreamcatchers. (Gull facts by Mollie!)")

    if gull_counter == 700:
            await interaction.channel.send("If every gull in Vel’s home demanded just one minute of individual attention, it would take almost 12 hours to hear everyone out. All 700 complaints are about his shower singing. (Gull facts by Mollie!)")

    if gull_counter == 750:
            await interaction.channel.send("Lined up beak to tail, the gulls in Vel’s abode would stretch approximately 450 meters. That’s more than a full lap of a standard running track. A horrible little conga line of consequences for his hotness. (Gull facts by Mollie!)")

    if gull_counter == 800:
            await interaction.channel.send("Vel’s abode now contains approximately 800 kilograms of gull. If distributed evenly across four bathroom scales, each would need to support 200 kilograms and 200 deeply uncooperative birds. (Gull facts by Mollie!)")

    if gull_counter == 850:
            await interaction.channel.send("There are approximately 46 meters of gull beak in Vel’s abode. That’s almost the length of an Olympic swimming pool. Imagine swimming a lap, except the water is angry and wants your chips. (Gull facts by Mollie!)")

    if gull_counter == 900:
            await interaction.channel.send("Vel’s abode now contains 1,800 wings. If every gull flapped once, that would be 1,800 individual wing downstrokes. We do not recommend this as Vel has already replaced his roof once in recent memory. (Gull facts by Mollie!)")

    if gull_counter == 925:
            await interaction.channel.send("If every gull in Vel’s abode contributed one dollar toward rent, he would have $925. They have instead contributed screaming and a fish they found somewhere. (Gull facts by Mollie!)")

    if gull_counter == 950:
            await interaction.channel.send("At approximately 6,000 feathers per gull, Vel’s abode now contains 5.7 million feathers. Somewhere beneath all of them is a man who used to own furniture. (Gull facts by Mollie!)")

    if gull_counter == 1000:
            await interaction.channel.send("Congratulations! Vel’s abode now contains approximately ONE METRIC TON of gull. We have reached the kilogull. His home is now a bulk shipment of consequences. (Gull facts by Mollie!)")


    if random.choice(range(50)) == 0:
        await interaction.channel.send("The rookery grows in number...")




# TAGGING COMMANDS

@tree.command(name = "updatetags", description = "Command for backend use by our tag team; please ignore!")
@app_commands.describe(record = "From the record ID field on the masterlist!")
async def updatetags(interaction, record : str, tags : str, mode : str, petnames: Optional[str] = "", fourthwallbreak: Optional[str] = "no"):
    await interaction.response.defer()
    allowed_users = [1185405398883258369, 490759913757212672, 1169014359842885726, 1089053035377999912, 1291121211643793449]

    if interaction.user.id not in allowed_users:
        await interaction.followup.send("Sorry, you do not have access to this command! The team behind the masterlist uses this to update tags quickly and efficiently, but unfortunately it can't be hidden from the full list of commands. You might have been looking for the `/tag` command to search for an audio by its tags.")
    else:
        for entry in audio_choices:
            if entry.recordID() == record:
                    this_audio = entry
        title = this_audio.name()


        if mode == "complete tags":
            corrected_string, warnings = canonify_tags(tags)
        elif mode == "extra tags":
            current_tags = this_audio.tag_string()[:-1]
            if current_tags[-1] != " ":
                current_tags += " "
            if tags[0] == "[" and tags[-1] == "]":
                full_tags = current_tags + tags
            else:
                full_tags = current_tags + "[" + tags + "]"
            corrected_string, warnings = canonify_tags(full_tags)
        else:
            warnings = ""
            corrected_string = this_audio.tag_string()[:-1]

        if len(warnings) > 0:
            await interaction.followup.send("Reminder to add the following tags if applicable! Respond to this message with any extra tags you'd like to add, enclosed in square brackets, or simply reply with \"no\" if you don't want to add any at this time."  + warnings)
            msg = await client.wait_for('message',timeout = 120.0,check = lambda m: m.author.id == interaction.user.id and m.channel.id == interaction.channel.id)
            response = msg.content.lower().strip()
            if response != "no":
                if response[0] == "[" and response[-1] == "]":
                    additional_tags = response
                else:
                    additional_tags = "[" + response + "]"
                edited_tags = corrected_string + " " + additional_tags
                corrected_string, warnings = canonify_tags(edited_tags)

        if further(corrected_string, warnings) and mode != "complete tags": 
            corrected_string += " [further tags needed]"


        sorted_tag_string = tag_sort(tag_sort(corrected_string))

        if mode == "complete tags":
            await interaction.followup.send(f'Tags for "{title}" (Record ID: {record}) written in canonical form as: {sorted_tag_string}', view = TagButton(tags = sorted_tag_string, audioID = record, names = petnames, wallbreak = fourthwallbreak, tagQ = True, userID = interaction.user.id))
            # mark_as_tagged(record)
        elif mode == "extra tags":
            await interaction.followup.send(f'Adding tags to "{title}" (Record ID: {record}) written in canonical form as: {sorted_tag_string}', view = TagButton(tags = sorted_tag_string, audioID = record, names = petnames, wallbreak = fourthwallbreak, tagQ = False, userID = interaction.user.id))
        elif mode == "petnames only":
            current_tags = this_audio.tag_string()[:-1].strip()
            await interaction.followup.send(f'Adding petnames to "{title}" (Record ID: {record}): {petnames}', view = TagButton(tags = current_tags, audioID = record, names = petnames, wallbreak = fourthwallbreak, tagQ = False,userID = interaction.user.id))
        elif mode == "fourth wall break only":
            current_tags = this_audio.tag_string()[:-1].strip()
            await interaction.followup.send(f'Updating fourth wall break for "{title}" (Record ID: {record}): {fourthwallbreak}', view = TagButton(tags = current_tags, audioID = record, names = petnames, wallbreak = fourthwallbreak, tagQ = False, userID = interaction.user.id))
        else: 
            await interaction.followup.send("Invalid choice for mode.")

            
@updatetags.autocomplete('mode')
async def updatetags_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    options = ["complete tags","extra tags","petnames only","fourth wall break only"]
    return [app_commands.Choice(name=opt, value=opt) for opt in options if current.lower() in opt.lower()]
@updatetags.autocomplete('fourthwallbreak')
async def updatetags_autocomplete_2(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    options = ["yes","no"]
    return [app_commands.Choice(name=opt, value=opt) for opt in options if current.lower() in opt.lower()]


def canonify_tags(raw_tags):
    corrected_tags = get_tags(raw_tags.lower().replace("’","'").strip())
    audio_tags = "[" + '] ['.join(corrected_tags) + "]"

    for tag in list(paired_tags.keys()):
        if tag in audio_tags and paired_tags[tag] not in audio_tags:
            audio_tags = audio_tags.replace(tag, paired_tags[tag] + " " + tag)

    # repeat for nested pairs
    for tag in list(paired_tags.keys()):
        if tag in audio_tags and paired_tags[tag] not in audio_tags:
            audio_tags = audio_tags.replace(tag, paired_tags[tag] + " " + tag)

    warnings = "" 
    for tag in list(flagged.keys()):
        if tag in audio_tags:
            count = 0
            for opt in flagged[tag]:
                if opt in audio_tags:
                    count += 1
            if count == 0:
                warnings += "\n- Remember to add " + " or ".join(flagged[tag])  + " if appropriate!"

    if "mdom" not in audio_tags and "msub" not in audio_tags and "switch" not in audio_tags and "vanilla" not in audio_tags:
        warnings += "\n- Consider adding a tag for relevant power dynamics ([mdom], [msub], [switch]) if any are present."

    if "4" not in audio_tags: 
        warnings += "\n- Audio needs a relevant gender tag! [M4F], [M4M], [M4A], [MM4F], [M4MF], etc"

    return audio_tags, warnings

def tag_sort(tag_string):
    tag_list = tag_string[1:-1].split('] [')
    dynamic_tags = ["mdom","msub","switch","mdom to msub","msub to mdom"]
    preamble_tags = []
    complete = True
    new_tags = []
    for tag in tag_list:
        if "4" in tag:
            preamble_tags = [tag] + preamble_tags
        elif  tag in dynamic_tags:
            preamble_tags = preamble_tags + [tag]
        elif "further tags needed" == tag:
            complete = False
        else:
            new_tags = new_tags + [tag]

    for entry in list(paired_tags.keys()):
        specific, general = entry[1:-1], paired_tags[entry][1:-1]
        if specific in new_tags and general in new_tags:
            spec_index, gen_index = new_tags.index(specific), new_tags.index(general)
            if spec_index > gen_index:
                new_tags.remove(specific)
                new_tags.insert(gen_index + 1,specific)
            else:
                new_tags.remove(general)
                new_tags.insert(spec_index, general)
    if not complete:
        new_tags = new_tags + ["further tags needed"]

    full_tags = preamble_tags + new_tags
    return "[" + "] [".join(full_tags) + "]"


def push_masterlist_update(interaction, audioID, tags, petnames, wallbreak, tagQ, userID):
    global audio_choices
    table = airtable_api.table('apprrNWlCwDHYj4wW', 'tblqwSpe5CdMuWHW6')

    # UPDATE MASTERLIST
    table.update(audioID, {"Tags" : tags})
    if len(petnames) != 0:
        table.update(audioID, {"Petnames Used" : petnames})
    if tagQ:
        table.update(audioID, {"Tagged?" : True, "Team ID" : str(userID)})
    if wallbreak == "yes":
        table.update(audioID, {"Fourth Wall Break?" : True})
    audio_choices = import_airtable_data()

    # PULL NEW ENTRY
    for entry in audio_choices:
        if entry.recordID() == audioID:
            return entry




@tree.command(name = "getcanonicaltags", description = "Returns canonicalized list of tags")
async def getcanonicaltags(interaction, tags : str):
    await interaction.response.defer()
    allowed_users = [1185405398883258369, 490759913757212672, 1169014359842885726, 1089053035377999912, 1291121211643793449]

    if interaction.user.id not in allowed_users:
        await interaction.followup.send("Sorry, you do not have access to this command! The team behind the masterlist uses this to update tags quickly and efficiently, but unfortunately it can't be hidden from the full list of commands. You might have been looking for the `/tag` command to search for an audio by its tags.")
    else:
        corrected_string, warnings = canonify_tags(tags)

        if len(warnings) > 0:
            await interaction.followup.send("Reminder to add the following tags if applicable! Respond to this message with any extra tags you'd like to add, enclosed in square brackets, or simply reply with \"no\" if you don't want to add any at this time."  + warnings)
            msg = await client.wait_for('message',timeout = 120.0,check = lambda m: m.author.id == interaction.user.id and m.channel.id == interaction.channel.id)
            response = msg.content.lower().strip()
            if response != "no":
                if response[0] == "[" and response[-1] == "]":
                    additional_tags = response
                else:
                    additional_tags = "[" + response + "]"
                edited_tags = corrected_string + " " + additional_tags
                new_corrected_string, new_warnings = canonify_tags(edited_tags)
                sorted_tag_string = tag_sort(tag_sort(new_corrected_string))
                if further(sorted_tag_string, new_warnings):
                    sorted_tag_string += " [further tags needed]"
            else:
                sorted_tag_string = tag_sort(tag_sort(corrected_string))
                if further(sorted_tag_string, warnings):
                    sorted_tag_string += " [further tags needed]"
        else:
            sorted_tag_string = tag_sort(tag_sort(corrected_string))
        
        await interaction.followup.send(sorted_tag_string)






@tree.command(name = "betatags", description = "Command for backend use by our tag team; please ignore!")
async def betatags(interaction, filename : str, tags : str):
    await interaction.response.defer()
    allowed_users = [1185405398883258369, 490759913757212672, 1169014359842885726, 1089053035377999912, 1291121211643793449]

    if interaction.user.id not in allowed_users:
        await interaction.followup.send("Sorry, you do not have access to this command! The team behind the masterlist uses this to update tags quickly and efficiently, but unfortunately it can't be hidden from the full list of commands. You might have been looking for the `/tag` command to search for an audio by its tags.")
    else:
        corrected_string, warnings = canonify_tags(tags)

        if len(warnings) > 0:
            await interaction.followup.send("Reminder to add the following tags if applicable! Respond to this message with any extra tags you'd like to add, enclosed in square brackets, or simply reply with \"no\" if you don't want to add any at this time."  + warnings)
            msg = await client.wait_for('message',timeout = 120.0,check = lambda m: m.author.id == interaction.user.id and m.channel.id == interaction.channel.id)
            response = msg.content.lower().strip()
            if response != "no":
                if response[0] == "[" and response[-1] == "]":
                    additional_tags = response
                else:
                    additional_tags = "[" + response + "]"
                edited_tags = corrected_string + " " + additional_tags
                new_corrected_string, new_warnings = canonify_tags(edited_tags)
                sorted_tag_string = tag_sort(tag_sort(new_corrected_string))
                if further(sorted_tag_string, new_warnings):
                    sorted_tag_string += " [further tags needed]"
            else:
                sorted_tag_string = tag_sort(tag_sort(corrected_string))
                if further(sorted_tag_string, warnings):
                    sorted_tag_string += " [further tags needed]"
        else:
            sorted_tag_string = tag_sort(tag_sort(corrected_string))
        

        table = airtable_api.table('app2ce30eI0NYrsAn', 'tblEiMkFjShd6wXkV')
        found = False
        for entry in table.all():
            if not found: 
                fields = list(entry.items())[2][1]
                data = list(fields.items())
                for pair in data:
                    if pair[0] == "File Name" or pair[0] == "Audio Name":
                        if filename.lower().strip() in pair[1].lower().strip() or pair[1].lower().strip() in filename.lower().strip():
                            audioID = list(entry.items())[0][1]
                            current = fields.get("Keywords & Tags","")
                            if len(current) > 0:
                                new_tag_string = current + "\n\nFull Tags: " + sorted_tag_string
                            else:
                                new_tag_string = sorted_tag_string
                            table.update(audioID, {"Keywords & Tags" : new_tag_string})
                            found = True
                            break

        if not found: 
            table.create({"Audio Name" : filename, "Keywords & Tags" : sorted_tag_string})

        await interaction.followup.send("Recording tags for \"" + filename + "\" as:\n\n" + sorted_tag_string)


        





@tree.command(name = "addaudio", description = "Add a new entry to the masterlist",  guild = discord.Object(COMMAND_SERVER))
@app_commands.describe(date = "In form MM-DD", url = "Link to the audio post", link = "Direct link to audio file on soundgasm")
async def addaudio(interaction, url : str, title : str, tags : str, description : str, exclusive : str, date : str, duration : str, scriptwriter: Optional[str] = "Vel", series: Optional[str] = "",   character : Optional[str] = "", gender : Optional[str] = "M4F", link: Optional[str] = "", subreddit: Optional[str] = ""):
    await interaction.response.defer()

    unsorted_tags, warnings = canonify_tags(tags)
    corrected_tags = tag_sort(tag_sort(unsorted_tags))
    if "further tags needed" not in corrected_tags:
        corrected_tags += " [further tags needed]"

    table = airtable_api.table('apprrNWlCwDHYj4wW', 'tblqwSpe5CdMuWHW6')
    record = table.create({"Title": title, "Tags": corrected_tags, "Audio Post Link": url,"Description": description,"Scriptwriter": scriptwriter,"Date": "2026-" + date, "Duration": duration_string(duration), "Series Name": series, "Public/Patreon": exclusive, "Recurring Characters": character, "Audience" : gender, "Direct Soundgasm Link" : link})
    if subreddit != "":
        table.update(record['id'], {"Subreddit" : subreddit})

    global audio_choices
    audio_choices = import_airtable_data()
    for entry in audio_choices:
        if entry.recordID() == record['id']:
            await interaction.followup.send(embed = entry.discord_post())
            break
@addaudio.autocomplete('exclusive')
async def addaudio_autocomplete_exclusive(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    options = ["Patreon Exclusive","Public"]
    return [app_commands.Choice(name=opt, value=opt) for opt in options if current.lower() in opt.lower()]
@addaudio.autocomplete('gender')
async def addaudio_autocomplete_gender(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    options = ["M4F", "M4M", "MM4F", "M4A", "MMM4F", "MF4F", "M4MF", "M4AA", "MM4A"]
    return [app_commands.Choice(name=opt, value=opt) for opt in options if current.lower() in opt.lower()]
@addaudio.autocomplete('subreddit')
async def addaudio_autocomplete_subreddit(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    options = ["GWA","DSP","GWA Gay","Profile","PTA"]
    return [app_commands.Choice(name=opt, value=opt) for opt in options if current.lower() in opt.lower()]




def further(tags, warnings):
    if "further tags needed" in tags:
        return False
    elif len(warnings) > 0:
        warning_list = warnings.split("\n")
        warning_list.remove('')
        if len(warning_list) == 1 and "power dynamics" in warning_list[0]:
            return False
        else:
            return True
    else:
        return False



@tree.command(name = "newtags", description = "Command for backend use by our tag team; please ignore!",guild = discord.Object(COMMAND_SERVER))
@app_commands.describe(record = "From the record ID field on the masterlist!")
async def newtags(interaction, record : str, tags : str, date: str):
    await interaction.response.defer()
    global audio_choices

    for entry in audio_choices:
        if entry.recordID() == record:
                this_audio = entry
    title = this_audio.name()

    corrected_string, warnings = canonify_tags(tags)

    if len(warnings) > 0:
        await interaction.followup.send("Reminder to add the following tags if applicable! Respond to this message with any extra tags you'd like to add, enclosed in square brackets, or simply reply with \"no\" if you don't want to add any at this time."  + warnings)
        msg = await client.wait_for('message',timeout = 120.0,check = lambda m: m.author.id == interaction.user.id and m.channel.id == interaction.channel.id)
        response = msg.content.lower().strip()
        if response != "no":
            if response[0] == "[" and response[-1] == "]":
                additional_tags = response
            else:
                additional_tags = "[" + response + "]"
            edited_tags = corrected_string + " " + additional_tags
            corrected_string, warnings = canonify_tags(edited_tags)

    if further(corrected_string, warnings): 
        corrected_string += " [further tags needed]"

    sorted_tag_string = tag_sort(tag_sort(corrected_string))

    # UPDATE MASTERLIST
    table = airtable_api.table('apprrNWlCwDHYj4wW', 'tblqwSpe5CdMuWHW6')
    table.update(record, {"Tags" : sorted_tag_string, "Date" : date})
    audio_choices = import_airtable_data()

    # PULL NEW ENTRY
    for entry in audio_choices:
        if entry.recordID() == record:
            await interaction.followup.send(embed = entry.discord_post())
            break




# BACKEND UTILITY COMMANDS #



@tree.command(name = "refresh", description = "sync airtable updates", guild = discord.Object(COMMAND_SERVER))
@app_commands.check(lambda u: u.user == taliya)
@app_commands.allowed_installs(guilds=True, users=False)
async def refresh(interaction):
    await interaction.response.defer()
    global audio_choices, tag_dictionary, collections, paired_tags, flagged, sorted_tag_list

    sorted_tag_list = read_from_file(TAGS_FILENAME)
    audio_choices = import_airtable_data()
    tag_dictionary = import_tag_dictionary()
    collections = import_collections()
    paired_tags, flagged = import_pairs()

    global all_characters, all_tags, all_collections, all_writers
    all_characters, all_tags, all_collections, all_writers = write_data_lists()
    
    await interaction.followup.send("Masterlist data sync'ed with Airtable updates.")
@refresh.error
async def refresh_error(interaction, error):
    await interaction.response.send_message("Permissions denied.")



@tree.command(name = "rerun", description = "manual force run daily loop function", guild = discord.Object(COMMAND_SERVER))
@app_commands.check(lambda u: u.user == taliya)
@app_commands.allowed_installs(guilds=True, users=False)
@app_commands.describe(option = "select which function to trigger")
async def rerun(interaction, option: str):
    await interaction.response.defer()
    global rerun_gg, rerun_daily, rerun_birthdays

    if option == "good girl":
        await interaction.followup.send("force rerunning good girl")
        rerun_gg = True
    elif option == "daily audio":
        await interaction.followup.send("force rerunning audio of the day")
        rerun_daily = True
    elif option == "birthdays":
        await interaction.followup.send("force rerunning birthdays")
        rerun_birthdays = True
    else:
        await interaction.followup.send("option not recognized")
@rerun.autocomplete('option')
async def rerun_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    options = ['good girl','daily audio', 'birthdays']
    return [app_commands.Choice(name=opt, value=opt) for opt in options if current.lower() in opt.lower()]
@rerun.error
async def rerun_error(interaction, error):
    await interaction.response.send_message("Permissions denied.")




@tree.command(name = "update", description = "updates times for upcoming events", guild = discord.Object(COMMAND_SERVER))
@app_commands.check(lambda u: u.user == taliya)
@app_commands.allowed_installs(guilds=True, users=False)
@app_commands.describe(option = "select which event to update")
@app_commands.describe(timestamp = "new updated universal timestamp")
async def update(interaction, option: str, timestamp: str):
    await interaction.response.defer()
    global twitch_time, live_time

    if option == "twitch stream":
        twitch_time = timestamp
        save_to_file(LIVETIMES_FILENAME,[live_time,twitch_time])
        await interaction.followup.send(f"Twitch stream time updated to {twitch_time}!")
    elif option == "live recording":
        live_time = timestamp
        save_to_file(LIVETIMES_FILENAME,[live_time,twitch_time])
        await interaction.followup.send(f"Live recording time updated to {live_time}!")
    else:
        await interaction.followup.send("option not recognized")
@update.autocomplete('option')
async def update_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    options = ['twitch stream','live recording']
    return [app_commands.Choice(name=opt, value=opt) for opt in options if current.lower() in opt.lower()]
@update.error
async def update_error(interaction, error):
    await interaction.response.send_message("Permissions denied.")




@tree.command(name = "status", description = "set bot status manually", guild = discord.Object(COMMAND_SERVER))
@app_commands.check(lambda u: u.user == taliya)
@app_commands.allowed_installs(guilds=True, users=False)
async def status(interaction, status: Optional[str] = ""):
    await interaction.response.defer()
    if len(status) != 0:
        await client.change_presence(activity = discord.Activity(type=discord.ActivityType.custom, name="custom", state=status))
    else:
        await client.change_presence(activity = discord.Activity(type=discord.ActivityType.listening, name = daily_audio.name(), details_url = daily_audio.link()))
    await interaction.followup.send("Status updated!")
@status.error
async def status_error(interaction, error):
    await interaction.response.send_message("Permissions denied.")



@tree.command(name = "botsend", description = "makes the bot send a specified message in given channel", guild = discord.Object(COMMAND_SERVER))
@app_commands.allowed_installs(guilds=True, users=False)
async def botsend(interaction, channel_id: str, message: str, paragraph: Optional[str] = ""):
    await interaction.response.defer()
    if len(paragraph) != 0:
        sent = await client.get_channel(int(channel_id)).send(message + " \n\n" + paragraph)
    else:
        sent = await client.get_channel(int(channel_id)).send(message)
    await interaction.followup.send("Message sent! " + sent.jump_url)
@botsend.error
async def botsend_error(interaction, error):
    await interaction.response.send_message("Permissions denied.")



@tree.command(name = "delittle", description = "capitalizes a string of words and tags", guild = discord.Object(COMMAND_SERVER))
@app_commands.allowed_installs(guilds=True, users=False)
async def delittle(interaction, taglist : str):
    await interaction.response.defer()
    if "[" in taglist and "]" in taglist:
        newlist = taglist[0]
        for i in range(1,len(taglist)):
            if taglist[-1+i] == "[" or taglist[-1+i] == " " or taglist[-1+i] == "-":
                newlist += taglist[i].capitalize()
            else:
                newlist += taglist[i]
    else:
        newlist = taglist[0].capitalize() + taglist[1]
        for i in range(2,len(taglist)):
            if taglist[-2+i] == "." and taglist[-1+i] == " ":
                newlist += taglist[i].capitalize()
            else:
                newlist += taglist[i]
    await interaction.followup.send(newlist)



@tree.command(name = "pipture", description = "add link to new picture of Pippin", guild = discord.Object(COMMAND_SERVER))
@app_commands.check(lambda u: u.user == taliya)
@app_commands.allowed_installs(guilds=True, users=False)
async def pipture(interaction, message_link: str):
    await interaction.response.defer()
    pippin_ids.append(message_link)
    save_to_file(PIPPIN_FILENAME,pippin_ids)
    await interaction.followup.send(f"Pipture logged! {message_link}")
@pipture.error
async def pipture_error(interaction, error):
    await interaction.response.send_message("Permissions denied.")


@tree.command(name = "forward_message", description = "add link to new picture of Pippin", guild = discord.Object(COMMAND_SERVER))
@app_commands.check(lambda u: u.user == taliya)
@app_commands.allowed_installs(guilds=True, users=False)
async def forward_message(interaction, message_id: str, from_channel: str, to_channel: str):
    await interaction.response.defer()
    fwd_channel = client.get_channel(int(to_channel))
    message = client.get_channel(int(from_channel)).get_partial_message(int(message_id))
    fwd_msg = await message.forward(fwd_channel)
    await interaction.followup.send(f"Message forwarded! {fwd_msg.jump_url}")
@forward_message.error
async def forward_message_error(interaction, error):
    await interaction.response.send_message("Permissions denied.")
@forward_message.autocomplete('from_channel')
async def forward_message_autocomplete_from(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    options = {"v spot" : VSPOT,"thirst traps" : PICS, "voice notes" : VNS, "writing" : WRITING,"abyss" : ABYSS, "horny jail" : HORNYJAIL, "release reactions" : RR, "bot spam" : GENERAL, "command" : COMMAND_CHANNEL_ID}
    return [app_commands.Choice(name=opt, value=str(options[opt])) for opt in list(options.keys()) if current.lower() in opt.lower()][:25]
@forward_message.autocomplete('to_channel')
async def forward_message_autocomplete_to(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    options = {"v spot" : VSPOT,"thirst traps" : PICS, "voice notes" : VNS, "writing" : WRITING,"abyss" : ABYSS, "horny jail" : HORNYJAIL, "release reactions" : RR, "bot spam" : GENERAL, "command" : COMMAND_CHANNEL_ID}
    return [app_commands.Choice(name=opt, value=str(options[opt])) for opt in list(options.keys()) if current.lower() in opt.lower()][:25]




@tree.command(name = "mod_embed", guild = discord.Object(COMMAND_SERVER))
@app_commands.check(lambda u: u.user == taliya)
@app_commands.allowed_installs(guilds=True, users=False)
async def mod_embed(interaction, name: str, intro: str, filename: str,embed_color: Optional[str] = "magenta",channel_id: Optional[str] = "1337426936435310754"):
    await interaction.response.defer()
    if embed_color == "magenta":
        custom_color = discord.Colour.magenta()
    elif embed_color == "gold":
        custom_color = discord.Colour.dark_gold()
    elif embed_color == "blue":
        custom_color = discord.Colour.blurple()
    mod_embed = discord.Embed(title = name, color = custom_color, description = intro)
    new_file = discord.File("thumbnails/" + filename, filename = filename)
    mod_embed.set_thumbnail(url = "attachment://" + filename)
    sent = await client.get_channel(int(channel_id)).send(embed=mod_embed)
    await sent.add_files(new_file)
    await interaction.followup.send("Message sent! " + sent.jump_url)


@tree.command(name = "embed_edit",guild = discord.Object(COMMAND_SERVER))
@app_commands.check(lambda u: u.user == taliya)
@app_commands.allowed_installs(guilds=True, users=False)
async def embed_edit(interaction, msg_id: str, filename: str):
    await interaction.response.defer()
    msg = await client.get_guild(GUILD).get_channel(1337426936435310754).fetch_message(msg_id)
    new_embed = msg.embeds[0]
    new_file = discord.File("thumbnails/" + filename, filename = filename)
    new_embed.set_thumbnail(url = "attachment://" + filename)
    new_msg = await msg.edit(embed = new_embed)
    await msg.add_files(new_file)
    await interaction.followup.send("Message sent! " + new_msg.jump_url)




@tree.command(name = "send_rules", guild = discord.Object(COMMAND_SERVER))
@app_commands.check(lambda u: u.user == taliya)
@app_commands.allowed_installs(guilds=True, users=False)
async def send_rules(interaction, mode: str):
    await interaction.response.defer()

    rule_block_a = "Please read and familiarize yourself with the rules of the Vel's Library server! If these rules are updated, you will be notified, but you will be responsible for learning and abiding by any such additions or revisions. \n\u200b"
    rule_block_b = "1. **Respect Vel's privacy about his real life.** Doxxing or any attempts to identify details about Vel's identity or personal life are strictly prohibited. Even if this behavior occurs outside the server, it will absolutely NOT be tolerated. This is non-negotiable; his two lives are separate for his safety. Vel's Library can't be evicted if his landlord finds out he does porn and doesn't like it, but real world Vel can. \n\n2. **Be respectful. **You must respect all users, regardless of whether or not you like them personally. Do not shame anyone's kinks (or lack thereof), even if you don't share those interests yourself. No shaming or negative comments about ANY bodies/body types will be tolerated, even if they are directed toward yourself. \n\n3. **No discriminatory or hateful language. ** No slurs, excessive insults, derogatory terms, or hate speech are allowed. This includes intentional usage of incorrect pronouns and any other such harassing language toward any marginalized communities, as well as offensive display names or profile pictures. \n\n4. **No threats.** Threats (direct or indirect) to other users of DOXXING, violence, rape, death, abuse, and other malicious intent are absolutely prohibited and will result in immediate action. \n\n5. **No sexualizing each other without consent.** Do not sexualize, flirt, or comment on the bodies of any community members without obtaining consent first. While we can't monitor this actively, if it is brought to our attention that people are receiving unwanted attention/advances (real or in jest), it will be considered a violation unless unrevoked consent can be verified. \n\u200b"
    rule_block_c = "6. **No selfies or photos/videos of your body.** We do not allow any photos of any members to be posted publicly in the server, even if your face is censored. Face cams are *not* permitted in VCs (but you may still do hand cams for activities like drawing or cooking). This is both for your own privacy and to remove the potential for judgement or body shaming. This rule applies even to cropped pictures meant solely to showcase tattoos or piercings; however, we do permit photos of your nails in the fashion channel. \n\n7. **Keep conversations about audios focused on Vel.** Please save discussion of other VAs and their audios for those creators’ own community spaces or your private DMs. \n\n8. **No advertisements without authorization.** Please do not advertise for other creators. You may share your own creative work in appropriate channels provided it does not violate rule 6, but do not advertise your own commissionable services or solicit engagement for your own content. You may not mention, or share links to, any commercial or gift donation platforms (such as Kofi, Throne, Patreon, etc) belonging to yourself or to others. Hinting about these sites is also __*not allowed*__. Please keep those to DMs. \n\n9. **No pornographic material outside of NSFW channels.** Porn and other adult/sexual material and discussions are only allowed in the appropriate age-restricted channels. \n\n10. **No AI.** The use of any of Vel's content in generative AI is strictly prohibited. \n\n11. **Listen to moderators.** If a moderator tags or DMs you in their official capacity, you are expected to address the message by replying and/or taking the action they recommended. Please refrain from blocking moderators. \n\u200b"
    rule_block_d = "12. **No spoiling Vel’s content.** For recently released audios, please keep discussion in the https://discord.com/channels/1148449914188218399/1150656210341732393 channel and use [spoiler text](https://support.discord.com/hc/en-us/articles/360022320632-Spoiler-Tags) as a courtesy. Spoilers (including memes, fanart, and teasing hints) about yet-to-be released audios recorded during weekly lives should only be shared in https://discord.com/channels/1148449914188218399/1274877049118396416. \n\n13. **No outright intoxication allowed in VCs.** We allow a drink or the equivalent of that for other substances but anything further is not allowed. Be sure to inform the people in VC of your intake of these substances. But most especially be responsible with your intake amount as to not cause discomfort with the people you join in VC. \n\n14. **No personal photos of people who are not members of this server.** This is due to a lack of explicit consent granted by the subject to feature in a server focused on porn. This applies to photos of anyone who isn't a public figure (for instance, your friend appearing in the background of a cat photo or a picture at dinner), since we have no way to verify consent. \n\n15. **Patreon/Discord exclusive content is not to be shared outside of the server without Vel's express permission.** Any and all images/videos/voice notes/writing shared by Vel in the server or Patreon should be treated as private unless posted publicly on his socials. \n\nFor more information, please feel free to reference https://discord.com/channels/1148449914188218399/1366039740301840405 and https://discord.com/channels/1148449914188218399/1365495051676946505, or ask anytime in the general channel! We're always happy to answer questions and clear up confusion so everyone can have a fun, safe, and relaxing time enjoying the horny merriment of the library."


    if mode == "edit":
        rule_channel = client.get_channel(1374549206286733322)

        msg_a = await rule_channel.fetch_message(1417702021213065347)
        msg_b = await rule_channel.fetch_message(1417702028255428738)
        msg_c = await rule_channel.fetch_message(1417702029421314210)
        msg_d = await rule_channel.fetch_message(1417702031619133534)

        # await msg_a.edit(content = rule_block_a)
        # await msg_b.edit(content = rule_block_b)
        await msg_c.edit(content = rule_block_c)
        await msg_d.edit(content = rule_block_d)

    if mode == "send":
        rule_channel = client.get_channel(1365724468332204113)

        await rule_channel.send(rule_block_a)
        await rule_channel.send(rule_block_b)
        await rule_channel.send(rule_block_c)
        await rule_channel.send(rule_block_d)

    await interaction.followup.send("Rules updated!")
@send_rules.autocomplete('mode')
async def send_rules_autocomplete(interaction: discord.Interaction, current: str) -> list[app_commands.Choice[str]]:
    options = ['edit','send']
    return [app_commands.Choice(name=opt, value=opt) for opt in options if current.lower() in opt.lower()]




# ON MESSSAGE ACTIONS #

@client.event
async def on_message(message):

    # allow modifications of state variables
    global voice_note_links, pippin_ids

    if message.author == client.user:
        return

    # logs new voice notes in the full list and forwards pics/videos to the pic channel
    if message.author == vel and len(message.attachments) != 0:
        allowed_pic_channels = [VSPOT, GYM, PETS]
        allowed_vn_channels = [VSPOT, RR, GEN]

        pic_channel = client.get_channel(PICS)
        vn_channel = client.get_channel(VNS)

        attached = message.attachments
        if attached[0].is_voice_message():
            if message.channel.id in allowed_vn_channels:
                voice_note_links.append(message.jump_url)
                save_to_file(ARCHIVE_FILENAME,voice_note_links)
                print("Vel voice note logged")
                await message.forward(vn_channel)
        elif attached[0].content_type.startswith("image") or attached[0].content_type.startswith("video"):
            if not "gif" in attached[0].url and not "tenor" in attached[0].url:
                if message.channel.id in allowed_pic_channels:
                    await message.forward(pic_channel)
                if message.channel.id == PETS:
                    pippin_ids.append(message.jump_url)
                    save_to_file(PIPPIN_FILENAME,pippin_ids)
                    print("Pippin picture logged!")

    if message.author == vel and len(message.content) > 1000: 
        allowed_writing_channels = [VSPOT, RR, HORNYJAIL, ABYSS]
        writing_channel = client.get_channel(WRITING)
        if message.channel.id in allowed_writing_channels: 
            await message.forward(writing_channel)
            await client.get_channel(COMMAND_CHANNEL_ID).send(f"{taliya.mention} new writing forwarded: {message.jump_url}. Use `/forward_message` for any addendums or content warnings!")

    if message.author == taliya and message.content.startswith("!track"):
        await track_patrons()

    audio_planning_ids = [1234217150294659103, 1169014359842885726, 1089053035377999912]
    if message.author.id in audio_planning_ids and message.content.startswith("!upcoming"):
        await upcoming_audios(False, vel, message.channel, False)
        
    if message.author.id in audio_planning_ids and message.content.startswith("!hammers"):
        await upcoming_audios(True, vel, message.channel, True)



    if message.content.startswith("!move") and message.channel.category_id == 1178075874906624140:
        mod = client.get_guild(GUILD).get_role(1239743183617790015)
        if mod in message.author.roles:
            await message.channel.edit(category = client.get_channel(1405614176952389643))

    if message.content.startswith("!delcome") and message.author.id == 1262940885251784785:
        del_msg = "Hi! I'm Del, one of the mods. We're happy to have you! \n\nIf you have a chance, we have some great info on the server in <#1366039740301840405> and <#1365495051676946505>.  <#1419427817380122664> explains all the channels we have! \n\nYou can find very hot photos of Vel in <#1363958978253557820> that he posts in <#1194499430410371173> along with past voice notes (VNs) that he's posted in <#1363978490436780214>.\n\nIf you have any questions, don't hesitate to ping or ask. <3"
        await message.channel.send(del_msg)

    if message.content.startswith("!purgereminders") and message.author == taliya:
        await client.get_channel(1491574892695523328).purge(check = lambda m : not m.pinned)

    if message.author == vel and message.content.startswith("!attack"):
        global gull_counter
        await message.channel.send(f"{gull_counter} gulls descend on the library. Fly, my children!")
        gull_counter = 0
        save_to_file(GULL_FILENAME, [str(gull_counter)])

    if (message.author == taliya or message.channel.id == 1550577326444781578) and message.content.startswith("!kinktober"):
        date = int(message.content[11:])
        await kinktober_announcement(message.channel, date)
    




@client.event
async def on_guild_channel_create(channel):
    if channel.category_id == 1178075874906624140:
        staff_role = client.get_guild(GUILD).get_role(1203228614414573633)
        nonmods = False
        for user in channel.members:
            mod_roles = [1148451019542499368, 1148452325539713114, 1155697576230781079, 1256838598401986561, 1239743183617790015,1203228614414573633]
            if user.top_role.id not in mod_roles:
                nonmods = True
                break 
        if nonmods: 
            await asyncio.sleep(0.5)
            await channel.send(f"Thank you for opening a ticket! **Please let us know what we can help you with.** If you're reporting an incident or raising a concern, it helps us to have as much information as possible, so feel free to include as much as you remember and are comfortable sharing (for instance, it's helpful and completely allowed to name names of the relevant folks involved, include screenshots, or type out specific quotes you can recall). The more specific you are, the more quickly we can address the issue and help everyone involved! \n\nFor your privacy, everything discussed in this ticket is 100% confidential and only ever discussed with other moderators. If we need to ask other people questions about their involvement, we will get your permission first, and also do our best to keep your role in this anonymous! Finally, if your issue concerns the actions of a moderator and you do not feel comfortable with them being present in the channel while you discuss it, this can absolutely be arranged, just say the word. \n\n**Once you ask your question, make your suggestion, or tell us about the issue/concern,** a member of our {staff_role.mention} will respond to help!")

# @client.event
# async def on_thread_create(thread):
#     perms = thread.permissions_for(client.get_guild(GUILD).get_role(1154619473773465610))
#     if perms.send_messages and not thread.locked and not thread.is_private():
#         all_threads.append(thread.jump_url)
#     save_to_file(THREADS_FILENAME,all_threads)



@client.event
async def on_member_update(before, after):
    if before.roles != after.roles:
        patron = client.get_guild(GUILD).get_role(1154619473773465610)
        not_patron = client.get_guild(GUILD).get_role(1417728496825794642)
        libcard = client.get_guild(GUILD).get_role(1148454184824360990)
        timeout = client.get_guild(GUILD).get_role(1433367457506000957)

        if patron in after.roles and patron not in before.roles:
            if timeout not in before.roles:
                await after.remove_roles(not_patron)
                await after.add_roles(libcard, reason = "Patreon membership renewed.")

                with open('audit-log.txt', 'a') as file:
                    now = datetime.datetime.now().strftime("%Y-%m-%d-%H:%M")
                    file.write(f"[{now}] Patreon membership renewed for User {after.id} ({after.name}). Roles updated from {[role.name for role in before.roles]} to {[role.name for role in after.roles]} \n")
                try: 
                    await after.send("Welcome back to the Vel's Library discord server! You can customize the channels you want to see and your roles — including entering yourself as eligible for Good Girl of the Day, if you wish — on the server's Channels & Roles page. (Unfortunately this can't be linked through DMs, so if you can't find the page, use the command `/roles` in the server — only you'll be able to see it). If you're having trouble or still missing channels, please submit a ticket through https://discord.com/channels/1148449914188218399/1192558831222411294 and we'll help you access them!")
                    print(f"welcome back message sent to {after.name}")
                except:
                    print(f'returning member {after.name} has closed DMs, welcome back message could not be sent')
            else:
                await after.remove_roles(patron, reason = "Access revoked.")
                print(f"Patreon role manually revoked for user {before.name}.")

                with open('audit-log.txt', 'a') as file:
                    now = datetime.datetime.now().strftime("%Y-%m-%d-%H:%M")
                    file.write(f"[{now}] Access forcibly removed for User {after.id} ({after.name}). Roles updated from {[role.name for role in before.roles]} to {[role.name for role in after.roles]} \n")

        elif patron in before.roles and patron not in after.roles:
            await after.remove_roles(libcard, reason = "No longer an active Patron.")
            if timeout not in before.roles:
                await after.add_roles(not_patron)

            with open('audit-log.txt', 'a') as file:
                now = datetime.datetime.now().strftime("%Y-%m-%d-%H:%M")
                file.write(f"[{now}] Patreon membership removed for User {after.id} ({after.name}). Roles updated from {[role.name for role in before.roles]} to {[role.name for role in after.roles]} \n")




@client.event
async def on_scheduled_event_create(event):
    global event_times
    if event.guild.id == 1382085398292856903:
        start = event.start_time
        # save update time 
        if start.hour == 0:
            event_times.append([event.id,[start.month, -1 + start.day, 23, start.minute]])
        else:
            event_times.append([event.id,[start.month,start.day, -1 + start.hour, start.minute]])
        with open(EVENTS_FILENAME, "w") as outfile:
            outfile.write(json.dumps(event_times))
        await client.get_channel(1382188782907822131).send(f"[New event]({event.url}) scheduled!")

@client.event
async def on_scheduled_event_delete(event):
    global event_times
    if event.guild.id == 1382085398292856903:
        for entry in event_times: 
            if entry[0] == event.id:
                event_times.remove(entry)
                with open(EVENTS_FILENAME, "w") as outfile:
                    outfile.write(json.dumps(event_times))
            print("event deleted")

@client.event
async def on_scheduled_event_update(before, after):
    global event_times
    if before.guild.id == 1382085398292856903:
        if before.start_time != after.start_time: 
            for entry in event_times: 
                if entry[0] == before.id:
                    event_times.remove(entry)
            start = after.start_time
            if start.hour == 0:
                event_times.append([after.id,[start.month, -1 + start.day, 23, start.minute]])
            else:
                event_times.append([after.id,[start.month,start.day, -1 + start.hour, start.minute]])
            with open(EVENTS_FILENAME, "w") as outfile:
                outfile.write(json.dumps(event_times))
            await client.get_channel(1382188782907822131).send(f"[{after.name}]({after.url}) has been re-scheduled!")






# DAILY LOOPING TASKS #
@tasks.loop(minutes = 1)
async def run_daily_loops():
    global rerun_daily, rerun_gg, rerun_birthdays
    if (datetime.datetime.now().hour == HOUR and datetime.datetime.now().minute == MINUTE):
        print("running daily tasks now")
        await announce_daily_audio()
        await choose_good_girl()
        await daily_balatro()
    if rerun_daily:
        await taliya.send("Re-running audio of the day.")
        rerun_daily = False
        await announce_daily_audio()
    if rerun_gg:
        await taliya.send("Re-running good girl of the day.")
        rerun_gg = False
        await choose_good_girl()
    if rerun_birthdays:
        await taliya.send("Re-running birthday wishes.")
        rerun_birthdays = False
        await birthday_wishes()

    if datetime.datetime.now().hour == 7 and datetime.datetime.now().minute == 0 and datetime.datetime.now().month == 10:
        await kinktober_announcement(client.get_channel(1249892325505896569), datetime.datetime.now().day)


    if (datetime.datetime.now().hour in REMINDER_HOURS and datetime.datetime.now().minute == 0):
        await reminder_pings()

    if datetime.datetime.now().weekday() == 0 and datetime.datetime.now().hour == 16 and datetime.datetime.now().minute == 0:
        await upcoming_audios(True, vel, client.get_channel(1396943304847003758),False)

    if (datetime.datetime.now().hour == MIDNIGHT and datetime.datetime.now().minute == MINUTE):
        await birthday_wishes()
        if datetime.datetime.now().weekday() == 0:
            await client.get_channel(COMMAND_CHANNEL_ID).send(content = "Remember to `/update` the live time to next Sunday at 4:30 PM and the stream time to next Sunday at 11:30 AM using [universal timestamps](https://r.3v.fi/discord-timestamps/), " + taliya.mention + "! Also save the latest [Twitch VOD](https://dashboard.twitch.tv/u/velslibrary/content/video-producer).",suppress_embeds = True)
            bot_channel = client.get_channel(GENERAL)
            await bot_channel.send("Reminder that we have the following threads you can join!")
            await list_threads(bot_channel)
            # await client.get_channel(1396943304847003758).send(content = f"Reminder to please note here what audios you recorded during today's live (or add them directly to the [pipeline]((https://airtable.com/app2ce30eI0NYrsAn/tblEiMkFjShd6wXkV/viwrFP3SYrCRn5aVC?blocks=hide)))! {vel.mention}")

    # global event_times
    # for event in event_times:
    #     utc = datetime.datetime.now(datetime.timezone.utc)
    #     if (utc.month == event[1][0] and utc.day == event[1][1] and utc.hour == event[1][2] and utc.minute == event[1][3]):
    #         await event_reminder(event)




async def track_patrons():
    LIBRARY_CARD = 1148454184824360990
    PATRON_ROLE = 1154619473773465610
    NOT_PATRON_ROLE = 1417728496825794642
    BOT_ROLE = 1155697576230781079

    library = client.get_guild(GUILD)
    lib_card = library.get_role(LIBRARY_CARD)
    patreon = library.get_role(PATRON_ROLE)
    not_patreon = library.get_role(NOT_PATRON_ROLE)
    bots = library.get_role(BOT_ROLE)

    all_members = library.members

    patron_count, non_patron_count, neither, bot_count, both = 0, 0, 0, 0, 0
    for member in all_members:
        if patreon in member.roles:
            if not_patreon not in member.roles:
                patron_count += 1
            else:
                both += 1
        elif not_patreon in member.roles:
            if patreon not in member.roles:
                non_patron_count += 1
        else:
            neither += 1
            if bots in member.roles:
                bot_count += 1
            else:
                print(member.display_name)

    check_str = str(len(all_members)) + " members \n" + str(patron_count) + " patrons \n" + str(non_patron_count) + " non-patrons \n" # + str(neither) + " neither (" + str(bot_count) +" bots) \n" + str(both) + " both \n"

    check_sum = len(all_members) - patron_count - non_patron_count - bot_count
    sum_str = f"Check sum: {check_sum == 0 and both == 0 and neither == bot_count} \n"

    error_str = ""

    for member in all_members:
        if lib_card in member.roles and patreon not in member.roles:
            error_str += member.name + " has library card but not patron \n"
        if lib_card not in member.roles and patreon in member.roles:
            error_str += member.name + " has patron but no library card \n"
        if not_patreon in member.roles and lib_card in member.roles:
            error_str += member.name + " has not patron but has library card \n"
        if not_patreon in member.roles and patreon in member.roles:
            error_str += member.name + " has both patron and not patron \n"
        if not_patreon not in member.roles and patreon not in member.roles and bots not in member.roles:
            error_str += member.name + " has neither patron nor not patron \n"

    await taliya.send(check_str + sum_str + error_str)


async def event_reminder(event):
    global event_times
    va_role = client.get_guild(1382085398292856903).get_role(1382088337497788528)
    everyone = client.get_guild(1382085398292856903).default_role
    event_ref = client.get_guild(1382085398292856903).get_scheduled_event(event[0])
    await client.get_channel(1382188782907822131).send(f"Reminder for {everyone} that [{event_ref.name}]({event_ref.url}) starts in one hour!")
    event_times.remove(event)
    with open(EVENTS_FILENAME, "w") as outfile:
        outfile.write(json.dumps(event_times))


async def upcoming_audios(mentionQ, at, channel, boldQ):
    pipeline_table = airtable_api.table('app2ce30eI0NYrsAn', 'tblEiMkFjShd6wXkV')
    upcoming = []
    for entry in pipeline_table.all():
        fields = list(entry.items())[2][1]
        if len(fields.get("Due Date","")) != 0 and fields["Status"] != "Posted":
            if fields["Imminent?"] <= 8 and fields["Imminent?"] >= 0:
                date_info = f"{fields.get("Day","Day of Week")}, {date_format(fields["Due Date"])}: "
                platform = fields.get("Platform","")
                repostQ = fields.get("Repost?",False)
                repost = ""
                if repostQ:
                    repost = " (Repost)"
                if len(platform) != 0:
                    platform = " [" + platform + "]" + repost
                audio_name =  fields.get("Audio Name", "Unnamed Audio")
                script = fields.get("Script Link","")
                if len(script) != 0:
                    if not repostQ:
                        audio_name += f" ([script]({fields["Script Link"]}) by {fields["Scriptwriter"]})"
                info_string = "- " + date_info + audio_name + platform
                upcoming.append([info_string, fields["Imminent?"]])
    if len(upcoming) == 0:
        response = "No audios scheduled for this upcoming week."
    else:
        preamble = "List of upcoming audios for the following week!"
        if mentionQ:
            preamble += " " + at.mention
        audio_string = "\n".join([item[0] for item in sorted(upcoming, key = lambda L: L[-1])])
        response = preamble + "\n" + audio_string + "\nMore details available [here](https://airtable.com/app2ce30eI0NYrsAn/tblEiMkFjShd6wXkV/viwrFP3SYrCRn5aVC?blocks=hide)."
    if boldQ:
        response = "**" + response + "**"
    await channel.send(content = response, suppress_embeds = True)

def date_format(date_string):
    raw_month, raw_date = date_string[5:7], date_string[8:10]
    if raw_month[0] == "0":
        month = raw_month[1]
    else:
        month = raw_month
    if raw_date[0] == "0":
        date = raw_date[1]
    else:
        date = raw_date
    return f"{month}/{date}"


async def kinktober_announcement(channel, date):
    prompt_table = airtable_api.table('appGWFF5O8on1mtsT', 'tblwvQFRlfofS15Wu')
    prompt_a, prompt_b, id_a, id_b, date_string = "","","","",""
    audio_a, audio_b = None, None 

    for entry in prompt_table.all():
        fields = list(entry.items())[2][1]
        entry_date = fields.get("Date","0000-00-00")
        if int(entry_date[-2:]) == date:
            prompt_a, prompt_b = fields["Tag One"], fields["Tag Two"]
            id_a, id_b = fields.get("Audio One ID",""), fields.get("Audio Two ID","")
            date_string = fields["Weekday"] + ", October " + str(date)
            break 

    for audio in audio_choices:
        if audio.recordID() == id_a:
            audio_a = audio
        elif audio.recordID() == id_b:
            audio_b = audio

    string_copy = "You can choose whichever prompt you like the best, or do both if you're feeling so inclined (separately or together)! You can write in whatever format you'd like. For ideas, feel free to use the prompts as tags in a `/randomaudio` search. Have fun and share your work in the https://discord.com/channels/1148449914188218399/1554667149933412423 thread!"

    await channel.send(f"## Kinktober Prompts for {date_string}\n- {prompt_a}\n- {prompt_b}\n{string_copy}")

    if audio_a is not None: 
        await channel.send(f"As inspiration for the prompt **{prompt_a}**, you could listen to:")
        await channel.send(embed=audio_a.discord_post())

    if audio_b is not None: 
        await channel.send(f"As inspiration for the prompt **{prompt_b}**, you could listen to:")
        await channel.send(embed=audio_b.discord_post())

    if datetime.datetime.now().month == 10: 
        await client.get_channel(1554667149933412423).send(f"Today's Kinktober Prompts!\n- {prompt_a}\n- {prompt_b}")
    else:
        await client.get_channel(1554669529941151824).send(f"Today's Kinktober Prompts!\n- {prompt_a}\n- {prompt_b}")






# AUDIO OF THE DAY #

# random choice of audios not in the recent list (imported from file)
def choose_next(options):
    recent = read_from_file(AUDIOS_FILENAME)
    choices = []

    for audio in options:
        if audio.name() not in recent:
            choices.append(audio)

    if len(choices) != 0:
        next_one = random.choice(choices)
    else:
        return None

    # add new choice to recent list and save to file
    recent.append(next_one.name())
    recent.pop(0)

    save_to_file(AUDIOS_FILENAME,recent)
    return next_one

# choose random audio from refreshed list of eligible options
def audio_of_the_day():
    # sync with airtable data to pull any masterlist updates
    global audio_choices
    audio_choices = import_airtable_data()

    daily_audio_options = []
    for audio in audio_choices:
        # ensure audio wasn't posted in the past four months
        nsfw = 'sfw' not in audio.tags() and 'behind the scenes' not in audio.tags()
        if audio.age() > 4 and nsfw:
            daily_audio_options.append(audio)  

    return choose_next(daily_audio_options)

# announce audio of the day
async def announce_daily_audio():
    try:
        guild = client.get_guild(GUILD)
        channel = client.get_channel(GENERAL)

        global daily_audio
        daily_audio = audio_of_the_day()

        if daily_audio is not None: 
            await channel.send(f"The audio of the day!")
            await channel.send(embed=daily_audio.discord_post())
            # await client.change_presence(activity = discord.Activity(type=discord.ActivityType.listening, name = daily_audio.name(), details_url = daily_audio.link()))
            await client.change_presence(activity = discord.CustomActivity(name = '🎧 ' + daily_audio.name()))
        else:
            await taliya.send("ERROR: no non-recent options for daily audio.")
    except:
        await taliya.send("Error in daily audio anouncement.")




# GOOD GIRL OF THE DAY #

# choose random winner not in the recent list (imported from file)
def choose_next_winner(options):
    recent = read_from_file(WINNERS_FILENAME)
    choices = []

    for user in options:
        if user.name not in recent:
            choices.append(user)
    remaining = [user.name for user in choices]

    if len(choices) != 0:
        winner = random.choice(choices)
    else:
        return None

    # add new choice to recent list and save to file
    recent.append(winner.name)
    recent.pop(0)

    save_to_file(OPTIONS_FILENAME,remaining)
    save_to_file(WINNERS_FILENAME,recent)
    return winner, len(remaining)

# announce good girl of the day and assign appropriate role
async def choose_good_girl():
    global good_girl
    try:
        guild = client.get_guild(GUILD)
        channel = client.get_channel(GENERAL)
        good_girl_role = guild.get_role(WINNER_ROLE)

        await asyncio.sleep(3)
        for member in good_girl_role.members:
            # remove good girl role from yesterday's winner
            await member.remove_roles(good_girl_role)
        
        if good_girl_role.name == "Good Boy":
            await good_girl_role.edit(name = "Good Girl")


        # choose new random winner for the day
        options_gg = [user for user in guild.get_role(OPTIONS_ROLE).members if active_member(user.id)]
        options_gb = [user for user in guild.get_role(ALT_OPTIONS_ROLE).members if active_member(user.id)]
        options = options_gg + options_gb
        winner, remaining_number = choose_next_winner(options)
        if remaining_number == 10: 
            await taliya.send("Only ten remaining options for good girl of the day.")


        if datetime.datetime.now().month == 6 and datetime.datetime.now().day == 9:
            winner = await client.fetch_user(1241573320114049078)

        # send message and assign good girl role to winner
        if winner is not None:
            if winner in options_gb:
                await good_girl_role.edit(name = "Good Boy")
                await channel.send(f'{winner.mention} is the good boy of the day!')

            else:
                await channel.send(f'{winner.mention} is the good girl of the day!')
            await winner.add_roles(good_girl_role)
            good_girl = winner.display_name
        else:
            await taliya.send("ERROR: no non-recent options for good girl of the day.")

        # randomly assign cum permissions
        winners = random.sample(options, 10)
        global cum_permission_ids
        cum_permission_ids  = [user.id for user in winners]
        if datetime.datetime.now().month == 12 and datetime.datetime.now().day == 25:
            cum_permission_ids.insert(0,1336919243735826533)
        permissions_string = "daily permissions assigned to: "
        for winner in winners:
            permissions_string += winner.display_name + ", "
        print(permissions_string)
        save_to_file(RECORD_FILENAME,[str(ids) for ids in cum_permission_ids])
    except:
        await taliya.send("Error in good girl of the day anouncement.")



# choose random balatro seed of the day
async def daily_balatro():
    try:
        global random_seed
        random_seed = ''.join(random.choices(string.ascii_uppercase+string.digits, k=8))
    except:
        await taliya.send("Error in daily balatro seed.")


# wishes people a happy birthday!
async def birthday_wishes():
    await client.get_channel(BIRTHDAY_CHANNEL).purge(check = lambda m : not((len(m.embeds) != 0) and (m.author == client.user)))
    todays = []
    for entry in birthdays:
        if datetime.datetime.now().month == entry[1] and datetime.datetime.now().day == entry[2]:
            if active_member(entry[0]):
                user = client.get_guild(GUILD).get_member(entry[0])
                todays.append(user.mention)
            else:
                print(f'user {entry[0]} no longer in server/no longer active patreon sub')

    for birthday_girl in todays:
        await client.get_channel(BIRTHDAY_CHANNEL).send("Happy birthday, " + birthday_girl + "!")


async def reminder_pings():
    ping_id = role_dictionary[datetime.datetime.now().hour]
    ping_role = client.get_guild(GUILD).get_role(ping_id)
    await client.get_channel(1491574892695523328).send(f"Pspspsps {ping_role.mention}, have you taken your meds? Eaten yet? Hydrated recently?")



# ON NEW MEMBER JOIN #

# DMs new user a welcome message with a link to the masterlist
@client.event
async def on_member_join(member):
    if member.guild.id == GUILD: 
        commands = "Type / to see a menu of all the available commands! Some commonly used ones are listed here.\n- `/randomaudio` randomly chosen audio from the masterlist \n- `/randomaudio [some] [tags]` random audio with these desired tag(s) \n- `/title phrase` for list of audios with that phrase in the title \n- `/tag [some] [tags]` for list of audios with those tag(s) \n- `/character name` for list of audios featuring a specific named character \n- `/masterlist` link to the masterlist \n- `/request` to suggest tags for Vel's voice notes \n- `/vn` for a random voice note \nPlease always feel welcome to ask questions about using the bot in the  https://discord.com/channels/1148449914188218399/1248773338726400040 channel!"
        command_embed = discord.Embed(title = "Vel's Library Bot Commands",description=commands)
        try: 
            await member.send("Welcome to the Vel's Library discord server! (Note, due to syncing issues between Patreon and Discord, it may take up to an hour for the server to become visible to you). \n\nThis account is the 'Card Catalog' bot that we use to search through Vel's content. Vel has over four hundred audios for you to enjoy, and the bot can help you explore the collection and find your next favorite audio. The bot can pick a random audio with your favorite tags for you to listen to, you can search for audios by title or tags, and much more! Some example commands are listed below, or you can send the command `/tutorial` to learn the basics. You can also find the masterlist of all of Vel's audios [here](<https://airtable.com/apprrNWlCwDHYj4wW/shrb4mT61rtxVW04M/tblqwSpe5CdMuWHW6/viwM1D86nvAQFsCMr>). \n\nEnjoy your time in the library!")
            await member.send(embed=command_embed)
            print(f'new member welcome message sent to {member.name}')
        except:
            print(f'new member {member.name} has closed DMs, welcome message could not be sent')
    elif member.guild.id == 1382085398292856903:
        print(GUILD)
        await client.get_channel(1382085398779527180).send(f"Welcome, {member.mention}!")




# DM ERROR MESSAGES #

@tree.error
async def on_error(interaction, error):
    print(str(error))
    unknown = "404 Not Found (error code: 10062): Unknown interaction"
    response_string = ""
    trce = "[Traceback](https://panel.pebblehost.com/server/91ec3214/files/edit/error-log.txt)"
    raw_options = interaction.data['options']
    if len(raw_options) != 0:
        options_string = ") with the following options: "
        for opt in raw_options:
            options_string += opt['name'] + " = " + opt['value'] + ", "
        options_string = options_string[:-2] + "\n\n"
    else:
        options_string = ")\n"

    if unknown in str(error):
        msg = await interaction.channel.send("Temporary server outage: please wait a minute and then try again!")
        response_string += f"\nResponded: {msg.jump_url} ('{msg.content}')"

    if isinstance(interaction.channel, discord.DMChannel):
        await taliya.send("**ERROR:** in *" + error.command.name + "* command in DM with " + interaction.user.display_name + " (" + trce +  options_string + str(error) + response_string)
    else:
        await taliya.send("**ERROR:** in *" + error.command.name + "* command in " + interaction.channel.jump_url + " (" + trce + options_string + str(error) + response_string)

    with open('error-log.txt', 'a') as file:
        now = datetime.datetime.now().strftime("%Y-%m-%d-%H:%M")
        file.write(f"\n\n[{now}] {str(error)} \n {traceback.format_exc()}")



@client.event
async def on_error(event, *args, **kwargs):
    message = args[0]
    if isinstance(message.channel, discord.DMChannel):
        await taliya.send("**ERROR:** DM with " + message.author.display_name + "\n**MESSAGE CONTENT:** " + message.content + "\n\n" + traceback.format_exc())
    else:
        await taliya.send("**ERROR:** " + message.jump_url + "\n**MESSAGE CONTENT:** " + message.content + "\n\n" + traceback.format_exc())

    with open('error-log.txt', 'a') as file:
        now = datetime.datetime.now().strftime("%Y-%m-%d-%H:%M")
        file.write(f"\n\n[{now}] on_error \n {traceback.format_exc()} \n")






# RUN BOT #

client.run(TOKEN)
