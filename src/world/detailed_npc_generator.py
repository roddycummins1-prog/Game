"""
Detailed NPC Generator.
Creates rich, unique NPCs with personalities, backstories, secrets, and behaviors.
"""

from typing import Dict, List, Tuple, Optional, Set, Any
from dataclasses import dataclass, field
import random

from ..core.entity import Entity
from .city_map import Building, Room, District


@dataclass
class PersonalityProfile:
    """A detailed personality profile for an NPC."""
    # Big Five personality traits (0-100)
    openness: int = 50  # Creativity, curiosity
    conscientiousness: int = 50  # Organization, dependability
    extraversion: int = 50  # Sociability, assertiveness
    agreeableness: int = 50  # Cooperation, trust
    neuroticism: int = 50  # Emotional instability, anxiety

    # Moral alignment
    lawfulness: int = 50  # 0=chaotic, 100=lawful
    goodness: int = 50  # 0=evil, 100=good

    # Character traits (derived from above)
    traits: List[str] = field(default_factory=list)

    # Motivations and fears
    primary_motivation: str = ""
    secondary_motivation: str = ""
    greatest_fear: str = ""

    # Quirks and habits
    quirks: List[str] = field(default_factory=list)
    speech_pattern: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            'openness': self.openness,
            'conscientiousness': self.conscientiousness,
            'extraversion': self.extraversion,
            'agreeableness': self.agreeableness,
            'neuroticism': self.neuroticism,
            'lawfulness': self.lawfulness,
            'goodness': self.goodness,
            'traits': self.traits.copy(),
            'primary_motivation': self.primary_motivation,
            'secondary_motivation': self.secondary_motivation,
            'greatest_fear': self.greatest_fear,
            'quirks': self.quirks.copy(),
            'speech_pattern': self.speech_pattern
        }


@dataclass
class Backstory:
    """An NPC's backstory and history."""
    birthplace: str = ""
    childhood: str = ""
    formative_event: str = ""
    how_they_got_here: str = ""
    years_in_city: int = 0
    family_status: str = ""
    secrets: List[str] = field(default_factory=list)
    past_occupations: List[str] = field(default_factory=list)
    significant_relationships: List[Dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'birthplace': self.birthplace,
            'childhood': self.childhood,
            'formative_event': self.formative_event,
            'how_they_got_here': self.how_they_got_here,
            'years_in_city': self.years_in_city,
            'family_status': self.family_status,
            'secrets': self.secrets.copy(),
            'past_occupations': self.past_occupations.copy(),
            'significant_relationships': [r.copy() for r in self.significant_relationships]
        }


class DetailedNPCGenerator:
    """
    Generates rich, detailed NPCs with unique personalities and stories.
    """

    def __init__(self, game: 'Game'):
        self.game = game

        # Name pools by origin/culture
        self.names = {
            'common_male': [
                'Aldric', 'Bram', 'Cedric', 'Darian', 'Edmund', 'Fendrel', 'Gareth',
                'Harald', 'Ivan', 'Jasper', 'Kael', 'Leoric', 'Marcus', 'Nolan',
                'Osric', 'Pierce', 'Quinn', 'Roland', 'Stefan', 'Theron', 'Ulric',
                'Victor', 'Willem', 'Yorick', 'Bertram', 'Conrad', 'Desmond', 'Edgar',
                'Felix', 'Gregory', 'Hugh', 'Isaac', 'Julian', 'Karl', 'Lionel',
                'Martin', 'Nicholas', 'Oliver', 'Patrick', 'Reginald', 'Samuel',
                'Thomas', 'Vincent', 'Walter', 'Albert', 'Bernard', 'Charles'
            ],
            'common_female': [
                'Aelara', 'Beatrice', 'Cordelia', 'Diana', 'Eleanor', 'Fiona',
                'Gwendolyn', 'Helena', 'Isolde', 'Juliana', 'Katerina', 'Lydia',
                'Margery', 'Nadia', 'Ophelia', 'Priscilla', 'Rose', 'Seraphina',
                'Tabitha', 'Ursula', 'Violet', 'Winifred', 'Agnes', 'Bridget',
                'Clara', 'Dorothy', 'Edith', 'Flora', 'Grace', 'Hannah', 'Iris',
                'Johanna', 'Katherine', 'Lucille', 'Mabel', 'Nora', 'Olive',
                'Patience', 'Rachel', 'Sarah', 'Thomasina', 'Una', 'Victoria', 'Willa'
            ],
            'noble_male': [
                'Aldrich', 'Beaumont', 'Cornelius', 'Demetrius', 'Everard',
                'Frederick', 'Godfrey', 'Humphrey', 'Ignatius', 'Justinian',
                'Leopold', 'Maximilian', 'Nathaniel', 'Oswald', 'Percival',
                'Reginald', 'Sebastian', 'Theobald', 'Valerian', 'Wolfgang'
            ],
            'noble_female': [
                'Adelaide', 'Beatrix', 'Celestine', 'Delphine', 'Evangeline',
                'Florentine', 'Giselle', 'Henrietta', 'Isadora', 'Josephine',
                'Lavinia', 'Mathilde', 'Nicolette', 'Octavia', 'Perpetua',
                'Rosalind', 'Seraphine', 'Theodora', 'Valentina', 'Wilhelmina'
            ]
        }

        self.surnames = {
            'common': [
                'Smith', 'Cooper', 'Fletcher', 'Miller', 'Baker', 'Carpenter',
                'Mason', 'Weaver', 'Tanner', 'Fisher', 'Hunter', 'Farmer',
                'Thatcher', 'Potter', 'Chandler', 'Ward', 'Stone', 'Wood',
                'Green', 'Brown', 'Black', 'White', 'Grey', 'Hill', 'Ford',
                'Brook', 'Field', 'Marsh', 'Lake', 'Dale', 'Cross', 'Kirk'
            ],
            'noble': [
                'Ashford', 'Blackwood', 'Coldwell', 'Darkmore', 'Everhart',
                'Fairfax', 'Goldwyn', 'Hartwell', 'Ironside', 'Justwell',
                'Kingsley', 'Lockwood', 'Moreland', 'Northcott', 'Oakley',
                'Pemberton', 'Queensbury', 'Ravenscroft', 'Stormwind', 'Thornwood',
                'Underhill', 'Valorian', 'Westbrook', 'Yarwood', 'Zellington'
            ]
        }

        # Personality traits pool
        self.positive_traits = [
            'brave', 'kind', 'honest', 'generous', 'loyal', 'patient', 'humble',
            'diligent', 'cheerful', 'compassionate', 'fair', 'forgiving',
            'gracious', 'helpful', 'idealistic', 'just', 'merciful', 'optimistic',
            'peaceful', 'reliable', 'sincere', 'thoughtful', 'virtuous', 'wise'
        ]

        self.negative_traits = [
            'arrogant', 'cruel', 'deceitful', 'greedy', 'jealous', 'lazy',
            'petty', 'rude', 'selfish', 'stubborn', 'vain', 'vengeful',
            'cowardly', 'cynical', 'dishonest', 'envious', 'fearful', 'gullible',
            'impatient', 'manipulative', 'nervous', 'paranoid', 'resentful', 'suspicious'
        ]

        self.neutral_traits = [
            'ambitious', 'cautious', 'competitive', 'curious', 'detached',
            'eccentric', 'frugal', 'guarded', 'independent', 'introverted',
            'observant', 'pragmatic', 'proud', 'quiet', 'reserved', 'secretive',
            'serious', 'skeptical', 'stoic', 'traditional', 'unconventional'
        ]

        # Motivations
        self.motivations = [
            'wealth and prosperity', 'power and influence', 'knowledge and wisdom',
            'love and family', 'revenge', 'redemption', 'freedom', 'security',
            'recognition and fame', 'adventure and excitement', 'justice',
            'protecting the innocent', 'religious devotion', 'artistic expression',
            'scientific discovery', 'political change', 'preserving tradition',
            'escaping the past', 'finding belonging', 'legacy'
        ]

        # Fears
        self.fears = [
            'death', 'poverty', 'abandonment', 'failure', 'exposure of secrets',
            'loss of loved ones', 'loss of status', 'imprisonment', 'betrayal',
            'the supernatural', 'disease', 'madness', 'being forgotten',
            'losing control', 'public humiliation', 'intimacy', 'the unknown',
            'authority', 'crowds', 'being alone'
        ]

        # Quirks
        self.quirks = [
            'always hums while working', 'collects unusual objects',
            'has a lucky charm they never part with', 'speaks to themselves',
            'has a nervous tick when lying', 'obsessively clean',
            'tells the same stories repeatedly', 'quotes proverbs constantly',
            'always arrives early', 'perpetually late', 'never makes eye contact',
            'stares intensely when speaking', 'laughs at inappropriate times',
            'counts everything', 'must touch doorframes when entering',
            'refuses to eat certain foods', 'sleeps with one eye open',
            'always sits with back to the wall', 'never sits down',
            'constantly fidgets with something', 'speaks in whispers',
            'speaks too loudly', 'uses overly formal language',
            'peppers speech with foreign words', 'makes up words'
        ]

        # Speech patterns
        self.speech_patterns = [
            'speaks slowly and deliberately', 'rapid, excitable speech',
            'uses many hand gestures', 'speaks in short, clipped sentences',
            'tends to ramble', 'very quiet, almost whispering',
            'booming, theatrical voice', 'mild stutter when nervous',
            'uses lots of slang', 'overly formal and proper',
            'frequently uses sarcasm', 'speaks in riddles and metaphors',
            'asks many questions', 'answers questions with questions',
            'trails off mid-sentence', 'interrupts constantly',
            'long dramatic pauses', 'laughs between sentences',
            'speaks in the third person', 'very monotone'
        ]

        # Backstory elements
        self.birthplaces = [
            'this very city', 'a small village to the north',
            'a farming hamlet to the south', 'a distant kingdom',
            'a coastal fishing village', 'a mountain mining town',
            'a forest settlement', 'a monastery', 'the streets (orphan)',
            'a traveling merchant family', 'a noble estate',
            'a foreign land across the sea', 'a border fortress',
            'a river trading post', 'a wealthy merchant district'
        ]

        self.childhoods = [
            'happy and uneventful', 'marked by poverty and hardship',
            'privileged but lonely', 'surrounded by siblings',
            'orphaned young', 'apprenticed early', 'sickly but survived',
            'wild and adventurous', 'strictly religious',
            'educated by scholars', 'working from a young age',
            'sheltered from the world', 'constantly moving',
            'marked by tragedy', 'full of mischief'
        ]

        self.formative_events = [
            'witnessed a crime that changed their worldview',
            'saved someone\'s life and found their purpose',
            'lost everything in a fire/flood/disaster',
            'discovered a hidden talent', 'betrayed by someone they trusted',
            'received unexpected kindness from a stranger',
            'survived a deadly illness', 'met a person who became their mentor',
            'made a terrible mistake they still regret',
            'had a religious or mystical experience',
            'discovered family secrets', 'fell in love for the first time',
            'faced death and survived', 'witnessed something supernatural',
            'made a powerful enemy', 'made an unlikely friend'
        ]

        self.secrets = [
            'has killed someone', 'is deeply in debt',
            'is having an affair', 'stole something valuable long ago',
            'knows a dark secret about a powerful person',
            'is not who they claim to be', 'has an addiction',
            'belongs to a secret society', 'has a hidden child',
            'committed a crime in their past', 'is a spy',
            'practices forbidden magic', 'is slowly going mad',
            'is planning something big', 'has a terminal illness',
            'is in love with someone forbidden', 'is being blackmailed',
            'witnessed a murder and said nothing', 'has noble blood',
            'communicates with criminals', 'has hidden wealth'
        ]

        # Occupations with detailed info
        self.occupations = {
            # Nobles and Ruling Class
            'lord': {
                'class': 'Noble', 'title_m': 'Lord', 'title_f': 'Lady',
                'wealth': (8000, 15000), 'stats': 'noble',
                'locations': ['castle', 'manor'],
                'typical_schedule': 'noble'
            },
            'noble': {
                'class': 'Noble', 'title_m': 'Sir', 'title_f': 'Lady',
                'wealth': (3000, 8000), 'stats': 'noble',
                'locations': ['manor', 'house_large'],
                'typical_schedule': 'noble'
            },
            'knight': {
                'class': 'Noble', 'title_m': 'Sir', 'title_f': 'Dame',
                'wealth': (1000, 3000), 'stats': 'warrior',
                'locations': ['castle', 'barracks', 'manor'],
                'typical_schedule': 'guard'
            },

            # Military and Guards
            'guard_captain': {
                'class': 'Commoner', 'title_m': 'Captain', 'title_f': 'Captain',
                'wealth': (300, 600), 'stats': 'warrior',
                'locations': ['barracks', 'guard_post'],
                'typical_schedule': 'guard'
            },
            'guard': {
                'class': 'Commoner', 'title_m': '', 'title_f': '',
                'wealth': (50, 150), 'stats': 'guard',
                'locations': ['barracks', 'guard_post'],
                'typical_schedule': 'guard'
            },
            'soldier': {
                'class': 'Commoner', 'title_m': '', 'title_f': '',
                'wealth': (40, 100), 'stats': 'guard',
                'locations': ['barracks'],
                'typical_schedule': 'guard'
            },

            # Religious
            'high_priest': {
                'class': 'Noble', 'title_m': 'High Priest', 'title_f': 'High Priestess',
                'wealth': (500, 1500), 'stats': 'wise',
                'locations': ['temple'],
                'typical_schedule': 'priest'
            },
            'priest': {
                'class': 'Commoner', 'title_m': 'Father', 'title_f': 'Mother',
                'wealth': (100, 300), 'stats': 'wise',
                'locations': ['temple', 'chapel'],
                'typical_schedule': 'priest'
            },
            'monk': {
                'class': 'Commoner', 'title_m': 'Brother', 'title_f': 'Sister',
                'wealth': (20, 80), 'stats': 'wise',
                'locations': ['monastery', 'temple'],
                'typical_schedule': 'priest'
            },
            'acolyte': {
                'class': 'Commoner', 'title_m': '', 'title_f': '',
                'wealth': (20, 60), 'stats': 'average',
                'locations': ['temple'],
                'typical_schedule': 'worker'
            },

            # Merchants and Traders
            'wealthy_merchant': {
                'class': 'Merchant', 'title_m': 'Master', 'title_f': 'Mistress',
                'wealth': (2000, 5000), 'stats': 'charismatic',
                'locations': ['house_large', 'warehouse'],
                'typical_schedule': 'merchant'
            },
            'merchant': {
                'class': 'Merchant', 'title_m': '', 'title_f': '',
                'wealth': (500, 1500), 'stats': 'charismatic',
                'locations': ['shop', 'house_medium'],
                'typical_schedule': 'merchant'
            },
            'shopkeeper': {
                'class': 'Merchant', 'title_m': '', 'title_f': '',
                'wealth': (200, 600), 'stats': 'average',
                'locations': ['shop'],
                'typical_schedule': 'merchant'
            },
            'innkeeper': {
                'class': 'Merchant', 'title_m': '', 'title_f': '',
                'wealth': (300, 800), 'stats': 'charismatic',
                'locations': ['inn', 'tavern'],
                'typical_schedule': 'innkeeper'
            },
            'tavernkeeper': {
                'class': 'Merchant', 'title_m': '', 'title_f': '',
                'wealth': (200, 500), 'stats': 'charismatic',
                'locations': ['tavern'],
                'typical_schedule': 'innkeeper'
            },

            # Artisans and Craftspeople
            'master_craftsman': {
                'class': 'Artisan', 'title_m': 'Master', 'title_f': 'Mistress',
                'wealth': (400, 1000), 'stats': 'skilled',
                'locations': ['workshop', 'guild_hall'],
                'typical_schedule': 'worker'
            },
            'blacksmith': {
                'class': 'Artisan', 'title_m': '', 'title_f': '',
                'wealth': (200, 500), 'stats': 'strong',
                'locations': ['workshop'],
                'typical_schedule': 'worker'
            },
            'carpenter': {
                'class': 'Artisan', 'title_m': '', 'title_f': '',
                'wealth': (150, 400), 'stats': 'skilled',
                'locations': ['workshop'],
                'typical_schedule': 'worker'
            },
            'baker': {
                'class': 'Artisan', 'title_m': '', 'title_f': '',
                'wealth': (100, 300), 'stats': 'average',
                'locations': ['shop'],
                'typical_schedule': 'baker'
            },
            'butcher': {
                'class': 'Artisan', 'title_m': '', 'title_f': '',
                'wealth': (100, 350), 'stats': 'strong',
                'locations': ['shop'],
                'typical_schedule': 'worker'
            },
            'tailor': {
                'class': 'Artisan', 'title_m': '', 'title_f': '',
                'wealth': (150, 400), 'stats': 'skilled',
                'locations': ['shop'],
                'typical_schedule': 'worker'
            },
            'cobbler': {
                'class': 'Artisan', 'title_m': '', 'title_f': '',
                'wealth': (100, 300), 'stats': 'skilled',
                'locations': ['shop'],
                'typical_schedule': 'worker'
            },
            'tanner': {
                'class': 'Artisan', 'title_m': '', 'title_f': '',
                'wealth': (100, 300), 'stats': 'hardy',
                'locations': ['workshop'],
                'typical_schedule': 'worker'
            },
            'jeweler': {
                'class': 'Artisan', 'title_m': '', 'title_f': '',
                'wealth': (400, 1000), 'stats': 'skilled',
                'locations': ['shop'],
                'typical_schedule': 'worker'
            },
            'apothecary': {
                'class': 'Artisan', 'title_m': '', 'title_f': '',
                'wealth': (200, 500), 'stats': 'educated',
                'locations': ['shop'],
                'typical_schedule': 'worker'
            },
            'apprentice': {
                'class': 'Commoner', 'title_m': '', 'title_f': '',
                'wealth': (20, 80), 'stats': 'average',
                'locations': ['workshop', 'shop'],
                'typical_schedule': 'worker',
                'age_range': (12, 18)
            },

            # Service Workers
            'servant': {
                'class': 'Peasant', 'title_m': '', 'title_f': '',
                'wealth': (20, 80), 'stats': 'average',
                'locations': ['manor', 'house_large'],
                'typical_schedule': 'servant'
            },
            'cook': {
                'class': 'Commoner', 'title_m': '', 'title_f': '',
                'wealth': (40, 120), 'stats': 'skilled',
                'locations': ['tavern', 'inn', 'manor'],
                'typical_schedule': 'worker'
            },
            'barmaid': {
                'class': 'Peasant', 'title_m': 'Barman', 'title_f': 'Barmaid',
                'wealth': (30, 100), 'stats': 'charismatic',
                'locations': ['tavern', 'inn'],
                'typical_schedule': 'innkeeper'
            },
            'stablehand': {
                'class': 'Peasant', 'title_m': '', 'title_f': '',
                'wealth': (20, 60), 'stats': 'hardy',
                'locations': ['stables'],
                'typical_schedule': 'worker'
            },

            # Laborers
            'laborer': {
                'class': 'Peasant', 'title_m': '', 'title_f': '',
                'wealth': (10, 50), 'stats': 'strong',
                'locations': ['warehouse', 'docks'],
                'typical_schedule': 'worker'
            },
            'dockworker': {
                'class': 'Commoner', 'title_m': '', 'title_f': '',
                'wealth': (30, 100), 'stats': 'strong',
                'locations': ['docks', 'warehouse'],
                'typical_schedule': 'worker'
            },
            'farmer': {
                'class': 'Peasant', 'title_m': '', 'title_f': '',
                'wealth': (30, 150), 'stats': 'hardy',
                'locations': ['market'],
                'typical_schedule': 'worker'
            },

            # Entertainment and Other
            'entertainer': {
                'class': 'Commoner', 'title_m': '', 'title_f': '',
                'wealth': (50, 200), 'stats': 'charismatic',
                'locations': ['tavern', 'inn'],
                'typical_schedule': 'entertainer'
            },
            'musician': {
                'class': 'Commoner', 'title_m': '', 'title_f': '',
                'wealth': (40, 180), 'stats': 'charismatic',
                'locations': ['tavern', 'inn', 'noble'],
                'typical_schedule': 'entertainer'
            },
            'scholar': {
                'class': 'Commoner', 'title_m': '', 'title_f': '',
                'wealth': (100, 400), 'stats': 'educated',
                'locations': ['temple', 'guild_hall'],
                'typical_schedule': 'noble'
            },
            'scribe': {
                'class': 'Commoner', 'title_m': '', 'title_f': '',
                'wealth': (80, 250), 'stats': 'educated',
                'locations': ['guild_hall', 'temple'],
                'typical_schedule': 'worker'
            },

            # Criminal Element
            'thief': {
                'class': 'Outcast', 'title_m': '', 'title_f': '',
                'wealth': (50, 300), 'stats': 'rogue',
                'locations': ['slums'],
                'typical_schedule': 'criminal'
            },
            'pickpocket': {
                'class': 'Outcast', 'title_m': '', 'title_f': '',
                'wealth': (20, 150), 'stats': 'rogue',
                'locations': ['market', 'slums'],
                'typical_schedule': 'criminal'
            },
            'fence': {
                'class': 'Outcast', 'title_m': '', 'title_f': '',
                'wealth': (200, 600), 'stats': 'charismatic',
                'locations': ['slums'],
                'typical_schedule': 'criminal'
            },
            'gang_member': {
                'class': 'Outcast', 'title_m': '', 'title_f': '',
                'wealth': (30, 150), 'stats': 'strong',
                'locations': ['slums', 'docks'],
                'typical_schedule': 'criminal'
            },
            'crime_boss': {
                'class': 'Outcast', 'title_m': '', 'title_f': '',
                'wealth': (1000, 3000), 'stats': 'charismatic',
                'locations': ['slums'],
                'typical_schedule': 'criminal'
            },

            # Down and Out
            'beggar': {
                'class': 'Beggar', 'title_m': '', 'title_f': '',
                'wealth': (0, 20), 'stats': 'poor',
                'locations': ['slums', 'market'],
                'typical_schedule': 'beggar'
            },
            'urchin': {
                'class': 'Beggar', 'title_m': '', 'title_f': '',
                'wealth': (0, 10), 'stats': 'poor',
                'locations': ['slums', 'market'],
                'typical_schedule': 'beggar',
                'age_range': (6, 14)
            },
        }

    def generate_npc(self, occupation: str, building: Optional[Building] = None,
                     home_building: Optional[Building] = None) -> Entity:
        """Generate a fully detailed NPC."""
        occ_data = self.occupations.get(occupation, self.occupations['laborer'])

        # Create entity
        npc = self.game.entities.create('npc')

        # Determine gender
        gender = random.choice(['male', 'female'])

        # Determine age
        age_range = occ_data.get('age_range', (18, 65))
        age = random.randint(*age_range)

        # Generate name based on class
        name_pool = 'noble_male' if occ_data['class'] == 'Noble' else 'common_male'
        if gender == 'female':
            name_pool = name_pool.replace('male', 'female')

        first_name = random.choice(self.names.get(name_pool, self.names['common_male']))

        surname_pool = 'noble' if occ_data['class'] == 'Noble' else 'common'
        surname = random.choice(self.surnames[surname_pool])

        # Get title
        title = occ_data.get(f'title_{gender[0]}', '')

        # Generate personality
        personality = self._generate_personality(occ_data)

        # Generate backstory
        backstory = self._generate_backstory(occupation, age, occ_data)

        # Create identity component
        from ..components.identity import IdentityComponent
        identity = IdentityComponent(
            name=first_name,
            surname=surname,
            title=title,
            gender=gender,
            age=age,
            social_class=occ_data['class'],
            occupation=occupation.replace('_', ' ').title(),
            description=self._generate_appearance_description(gender, age, occ_data)
        )
        npc.add_component('identity', identity)

        # Create stats
        from ..components.stats import StatsComponent, SkillsComponent, CharacterClassComponent
        stats = self._generate_stats(occ_data.get('stats', 'average'))
        npc.add_component('stats', stats)

        skills = self._generate_skills(occupation)
        npc.add_component('skills', skills)

        char_class = CharacterClassComponent(
            background=occupation.replace('_', ' ').title()
        )
        npc.add_component('class', char_class)

        # Create wealth
        from ..components.economic import WealthComponent, InventoryComponent
        wealth_range = occ_data.get('wealth', (10, 100))
        gold = random.randint(*wealth_range)
        wealth = WealthComponent(
            gold=gold,
            income_daily=gold // 30
        )
        npc.add_component('wealth', wealth)

        inventory = InventoryComponent()
        npc.add_component('inventory', inventory)

        # Create physical component
        from ..components.physical import PhysicalComponent, LocationComponent
        physical = PhysicalComponent(
            height=random.randint(155, 185) if gender == 'male' else random.randint(150, 175),
            weight=random.randint(60, 90) if gender == 'male' else random.randint(50, 75),
            health=random.randint(8, 12) + stats.constitution_mod,
            max_health=10 + stats.constitution_mod
        )
        npc.add_component('physical', physical)

        # Location - will be set by city populator
        work_loc = building.entrance_room_id if building else None
        home_loc = home_building.entrance_room_id if home_building else work_loc
        location = LocationComponent(
            current_location_id=work_loc,
            work_location_id=work_loc,
            home_location_id=home_loc
        )
        npc.add_component('location', location)

        # Create social components
        from ..components.social import RelationshipComponent, ReputationComponent
        relationships = RelationshipComponent()
        npc.add_component('relationship', relationships)

        # Reputation based on class and occupation
        base_rep = {
            'Noble': 70, 'Merchant': 55, 'Artisan': 50,
            'Commoner': 45, 'Peasant': 40, 'Beggar': 25, 'Outcast': 30
        }
        reputation = ReputationComponent(
            general_reputation=base_rep.get(occ_data['class'], 45) + random.randint(-10, 10)
        )
        npc.add_component('reputation', reputation)

        # Create AI component with personality
        from ..components.ai import AIComponent, ScheduleComponent
        ai = AIComponent(
            personality_traits=personality.traits,
            morale=50 + random.randint(-20, 20),
            bravery=personality.lawfulness // 2 + random.randint(-10, 10),
            aggression=100 - personality.agreeableness + random.randint(-10, 10),
            will_report_crimes=personality.lawfulness > 50,
            is_corrupt=random.random() < (0.3 if personality.goodness < 40 else 0.05)
        )

        # Store extended personality and backstory in AI memories
        ai.memories.append({
            'type': 'personality',
            'data': personality.to_dict(),
            'importance': 100
        })
        ai.memories.append({
            'type': 'backstory',
            'data': backstory.to_dict(),
            'importance': 100
        })

        npc.add_component('ai', ai)

        # Create schedule
        schedule = self._generate_schedule(occ_data.get('typical_schedule', 'worker'),
                                          work_loc, home_loc)
        npc.add_component('schedule', schedule)

        # Add tags
        npc.add_tag(occ_data['class'].lower())
        npc.add_tag(occupation)

        # Store building associations
        if building:
            building.workers.append(npc.id)
        if home_building and home_building != building:
            home_building.residents.append(npc.id)

        return npc

    def _generate_personality(self, occ_data: Dict) -> PersonalityProfile:
        """Generate a detailed personality profile."""
        profile = PersonalityProfile()

        # Generate Big Five traits with some occupation influence
        stat_type = occ_data.get('stats', 'average')

        # Base randomization
        profile.openness = random.randint(20, 80)
        profile.conscientiousness = random.randint(20, 80)
        profile.extraversion = random.randint(20, 80)
        profile.agreeableness = random.randint(20, 80)
        profile.neuroticism = random.randint(20, 80)

        # Occupation modifiers
        if stat_type == 'noble':
            profile.openness += 15
            profile.extraversion += 10
        elif stat_type == 'charismatic':
            profile.extraversion += 20
            profile.agreeableness += 10
        elif stat_type == 'rogue':
            profile.conscientiousness -= 15
            profile.neuroticism += 10
        elif stat_type == 'warrior':
            profile.conscientiousness += 15
            profile.neuroticism -= 10
        elif stat_type == 'wise':
            profile.openness += 10
            profile.agreeableness += 10

        # Clamp values
        for attr in ['openness', 'conscientiousness', 'extraversion', 'agreeableness', 'neuroticism']:
            setattr(profile, attr, max(0, min(100, getattr(profile, attr))))

        # Moral alignment (with some class influence)
        if occ_data['class'] in ['Noble', 'Commoner']:
            profile.lawfulness = random.randint(40, 90)
        elif occ_data['class'] == 'Outcast':
            profile.lawfulness = random.randint(10, 50)
        else:
            profile.lawfulness = random.randint(30, 70)

        profile.goodness = random.randint(30, 80)
        if occ_data['class'] == 'Outcast':
            profile.goodness = random.randint(20, 60)

        # Generate traits based on Big Five
        profile.traits = []

        # Add traits based on scores
        if profile.openness > 60:
            profile.traits.append(random.choice(['curious', 'creative', 'imaginative']))
        if profile.conscientiousness > 60:
            profile.traits.append(random.choice(['diligent', 'organized', 'reliable']))
        elif profile.conscientiousness < 40:
            profile.traits.append(random.choice(['careless', 'lazy', 'spontaneous']))
        if profile.extraversion > 60:
            profile.traits.append(random.choice(['outgoing', 'talkative', 'energetic']))
        elif profile.extraversion < 40:
            profile.traits.append(random.choice(['reserved', 'quiet', 'introspective']))
        if profile.agreeableness > 60:
            profile.traits.append(random.choice(['kind', 'trusting', 'helpful']))
        elif profile.agreeableness < 40:
            profile.traits.append(random.choice(['competitive', 'suspicious', 'stubborn']))
        if profile.neuroticism > 60:
            profile.traits.append(random.choice(['anxious', 'moody', 'sensitive']))

        # Add a random trait
        all_traits = self.positive_traits + self.negative_traits + self.neutral_traits
        profile.traits.append(random.choice(all_traits))
        profile.traits = list(set(profile.traits))[:5]  # Unique, max 5

        # Motivations and fears
        profile.primary_motivation = random.choice(self.motivations)
        profile.secondary_motivation = random.choice([m for m in self.motivations
                                                      if m != profile.primary_motivation])
        profile.greatest_fear = random.choice(self.fears)

        # Quirks and speech
        num_quirks = random.randint(1, 3)
        profile.quirks = random.sample(self.quirks, num_quirks)
        profile.speech_pattern = random.choice(self.speech_patterns)

        return profile

    def _generate_backstory(self, occupation: str, age: int,
                           occ_data: Dict) -> Backstory:
        """Generate a backstory for an NPC."""
        backstory = Backstory()

        backstory.birthplace = random.choice(self.birthplaces)
        backstory.childhood = random.choice(self.childhoods)
        backstory.formative_event = random.choice(self.formative_events)

        # Years in city based on age and birthplace
        if backstory.birthplace == 'this very city':
            backstory.years_in_city = age
            backstory.how_they_got_here = "born and raised here"
        else:
            backstory.years_in_city = random.randint(1, min(age - 15, 30)) if age > 16 else age
            arrival_reasons = [
                "came seeking work", "fled from trouble", "followed family",
                "was brought as a child", "came to make their fortune",
                "arrived with a merchant caravan", "was sent here by their family",
                "escaped a bad situation", "came to learn a trade",
                "was assigned here by their order"
            ]
            backstory.how_they_got_here = random.choice(arrival_reasons)

        # Family status
        family_statuses = [
            "married with children", "married, no children", "widowed",
            "single, never married", "divorced/separated", "it's complicated",
            "estranged from family", "close with extended family",
            "orphaned", "family elsewhere"
        ]
        backstory.family_status = random.choice(family_statuses)

        # Secrets (1-3 per person, 30% chance of having a significant secret)
        if random.random() < 0.3:
            backstory.secrets.append(random.choice(self.secrets))
        if random.random() < 0.1:
            backstory.secrets.append(random.choice([s for s in self.secrets
                                                   if s not in backstory.secrets]))

        return backstory

    def _generate_appearance_description(self, gender: str, age: int,
                                         occ_data: Dict) -> str:
        """Generate a brief appearance description."""
        builds = ['thin', 'average', 'stocky', 'muscular', 'heavyset', 'wiry', 'lanky']
        if occ_data.get('stats') == 'strong':
            builds = ['muscular', 'stocky', 'powerfully built', 'broad-shouldered']
        elif occ_data.get('stats') == 'rogue':
            builds = ['thin', 'wiry', 'lithe', 'lean']

        build = random.choice(builds)

        hair_colors = ['black', 'brown', 'dark brown', 'light brown', 'auburn',
                       'red', 'blonde', 'grey', 'white', 'silver']
        if age > 50:
            hair_colors = ['grey', 'white', 'silver', 'grey-streaked']

        eye_colors = ['brown', 'dark brown', 'hazel', 'green', 'blue', 'grey']

        features = [
            'a friendly face', 'sharp features', 'a weathered face', 'kind eyes',
            'a stern expression', 'laugh lines', 'a prominent nose', 'high cheekbones',
            'a square jaw', 'delicate features', 'a warm smile', 'piercing gaze',
            'a tired look', 'an alert expression', 'calloused hands'
        ]

        return (f"A {build} {gender} with {random.choice(hair_colors)} hair and "
                f"{random.choice(eye_colors)} eyes. They have {random.choice(features)}.")

    def _generate_stats(self, stat_type: str) -> 'StatsComponent':
        """Generate stats based on archetype."""
        from ..components.stats import StatsComponent

        base = {'strength': 10, 'dexterity': 10, 'constitution': 10,
                'intelligence': 10, 'wisdom': 10, 'charisma': 10}

        modifiers = {
            'noble': {'intelligence': 2, 'charisma': 3, 'wisdom': 1},
            'warrior': {'strength': 4, 'constitution': 3, 'dexterity': 2},
            'guard': {'strength': 3, 'constitution': 2, 'dexterity': 1},
            'strong': {'strength': 4, 'constitution': 2},
            'skilled': {'dexterity': 3, 'intelligence': 2, 'wisdom': 1},
            'charismatic': {'charisma': 4, 'wisdom': 1, 'intelligence': 1},
            'wise': {'wisdom': 4, 'intelligence': 2, 'charisma': 1},
            'educated': {'intelligence': 3, 'wisdom': 2, 'charisma': 1},
            'rogue': {'dexterity': 4, 'charisma': 2, 'intelligence': 1},
            'hardy': {'constitution': 3, 'strength': 2},
            'poor': {'strength': -2, 'constitution': -1},
            'average': {}
        }

        mods = modifiers.get(stat_type, {})
        for stat, mod in mods.items():
            base[stat] += mod + random.randint(-2, 2)

        for stat in base:
            base[stat] = max(3, min(18, base[stat]))

        return StatsComponent(**base)

    def _generate_skills(self, occupation: str) -> 'SkillsComponent':
        """Generate skill proficiencies."""
        from ..components.stats import SkillsComponent

        skills = SkillsComponent()

        occupation_skills = {
            'guard': ['athletics', 'intimidation', 'perception'],
            'guard_captain': ['athletics', 'intimidation', 'insight', 'persuasion'],
            'knight': ['athletics', 'animal_handling', 'persuasion'],
            'thief': ['stealth', 'sleight_of_hand', 'deception', 'perception'],
            'priest': ['religion', 'insight', 'persuasion', 'medicine'],
            'monk': ['religion', 'insight', 'history'],
            'noble': ['history', 'persuasion', 'insight'],
            'lord': ['history', 'persuasion', 'insight', 'intimidation'],
            'merchant': ['persuasion', 'insight', 'deception'],
            'blacksmith': ['athletics'],
            'innkeeper': ['persuasion', 'insight', 'perception'],
            'entertainer': ['performance', 'persuasion', 'acrobatics'],
            'scholar': ['history', 'arcana', 'investigation'],
            'apothecary': ['medicine', 'nature'],
        }

        for skill in occupation_skills.get(occupation, []):
            skills.add_proficiency(skill)

        return skills

    def _generate_schedule(self, schedule_type: str,
                          work_loc: Optional[str],
                          home_loc: Optional[str]) -> 'ScheduleComponent':
        """Generate a daily schedule."""
        from ..components.ai import ScheduleComponent, ScheduleEntry

        schedule = ScheduleComponent(schedule_type=schedule_type)

        schedules = {
            'worker': [
                ScheduleEntry(6, 7, 'waking', home_loc),
                ScheduleEntry(7, 8, 'eating', home_loc),
                ScheduleEntry(8, 12, 'working', work_loc),
                ScheduleEntry(12, 13, 'eating', work_loc),
                ScheduleEntry(13, 18, 'working', work_loc),
                ScheduleEntry(18, 20, 'socializing', None),
                ScheduleEntry(20, 21, 'eating', home_loc),
                ScheduleEntry(21, 6, 'resting', home_loc),
            ],
            'noble': [
                ScheduleEntry(8, 9, 'waking', home_loc),
                ScheduleEntry(9, 10, 'eating', home_loc),
                ScheduleEntry(10, 13, 'business', work_loc),
                ScheduleEntry(13, 15, 'eating', home_loc),
                ScheduleEntry(15, 18, 'socializing', None),
                ScheduleEntry(18, 21, 'leisure', home_loc),
                ScheduleEntry(21, 8, 'resting', home_loc),
            ],
            'guard': [
                ScheduleEntry(5, 6, 'waking', home_loc),
                ScheduleEntry(6, 14, 'patrolling', work_loc),
                ScheduleEntry(14, 15, 'eating', work_loc),
                ScheduleEntry(15, 17, 'training', work_loc),
                ScheduleEntry(17, 20, 'resting', home_loc),
                ScheduleEntry(20, 5, 'resting', home_loc),
            ],
            'innkeeper': [
                ScheduleEntry(7, 8, 'waking', home_loc),
                ScheduleEntry(8, 9, 'eating', work_loc),
                ScheduleEntry(9, 14, 'working', work_loc),
                ScheduleEntry(14, 15, 'eating', work_loc),
                ScheduleEntry(15, 23, 'working', work_loc),
                ScheduleEntry(23, 7, 'resting', home_loc),
            ],
            'merchant': [
                ScheduleEntry(6, 7, 'waking', home_loc),
                ScheduleEntry(7, 8, 'eating', home_loc),
                ScheduleEntry(8, 18, 'working', work_loc),
                ScheduleEntry(18, 19, 'eating', home_loc),
                ScheduleEntry(19, 21, 'leisure', home_loc),
                ScheduleEntry(21, 6, 'resting', home_loc),
            ],
            'priest': [
                ScheduleEntry(5, 6, 'praying', work_loc),
                ScheduleEntry(6, 7, 'eating', work_loc),
                ScheduleEntry(7, 12, 'working', work_loc),
                ScheduleEntry(12, 13, 'eating', work_loc),
                ScheduleEntry(13, 17, 'working', work_loc),
                ScheduleEntry(17, 18, 'praying', work_loc),
                ScheduleEntry(18, 21, 'studying', work_loc),
                ScheduleEntry(21, 5, 'resting', home_loc),
            ],
            'criminal': [
                ScheduleEntry(10, 11, 'waking', home_loc),
                ScheduleEntry(11, 12, 'eating', None),
                ScheduleEntry(12, 18, 'lurking', None),
                ScheduleEntry(18, 22, 'socializing', None),
                ScheduleEntry(22, 4, 'working', None),
                ScheduleEntry(4, 10, 'resting', home_loc),
            ],
            'beggar': [
                ScheduleEntry(6, 7, 'waking', home_loc),
                ScheduleEntry(7, 20, 'begging', None),
                ScheduleEntry(20, 6, 'resting', home_loc),
            ],
            'baker': [
                ScheduleEntry(3, 4, 'waking', home_loc),
                ScheduleEntry(4, 6, 'working', work_loc),
                ScheduleEntry(6, 14, 'working', work_loc),
                ScheduleEntry(14, 15, 'eating', work_loc),
                ScheduleEntry(15, 18, 'leisure', home_loc),
                ScheduleEntry(18, 3, 'resting', home_loc),
            ],
            'entertainer': [
                ScheduleEntry(10, 11, 'waking', home_loc),
                ScheduleEntry(11, 12, 'eating', None),
                ScheduleEntry(12, 17, 'practicing', home_loc),
                ScheduleEntry(17, 18, 'eating', None),
                ScheduleEntry(18, 24, 'performing', work_loc),
                ScheduleEntry(0, 10, 'resting', home_loc),
            ],
            'servant': [
                ScheduleEntry(5, 6, 'waking', home_loc),
                ScheduleEntry(6, 22, 'working', work_loc),
                ScheduleEntry(22, 5, 'resting', home_loc),
            ],
        }

        schedule.entries = schedules.get(schedule_type, schedules['worker'])
        return schedule


def populate_city_with_npcs(game: 'Game', city_map: 'CityMap') -> List[Entity]:
    """Populate a city map with appropriate NPCs."""
    generator = DetailedNPCGenerator(game)
    npcs = []

    for building in city_map.buildings.values():
        building_npcs = _get_npcs_for_building(building)

        for occupation, count in building_npcs.items():
            for _ in range(count):
                npc = generator.generate_npc(occupation, building)
                npcs.append(npc)

    return npcs


def _get_npcs_for_building(building: Building) -> Dict[str, int]:
    """Determine what NPCs should be in a building."""
    building_npcs = {
        'tavern': {'tavernkeeper': 1, 'barmaid': 2, 'cook': 1},
        'dive_bar': {'tavernkeeper': 1, 'barmaid': 1},
        'inn': {'innkeeper': 1, 'barmaid': 2, 'cook': 1, 'servant': 2},
        'general_store': {'shopkeeper': 1},
        'bakery': {'baker': 1, 'apprentice': 1},
        'butcher': {'butcher': 1},
        'blacksmith': {'blacksmith': 1, 'apprentice': 1},
        'carpenter': {'carpenter': 1, 'apprentice': 1},
        'tailor': {'tailor': 1},
        'cobbler': {'cobbler': 1},
        'jeweler': {'jeweler': 1},
        'apothecary': {'apothecary': 1},
        'temple': {'high_priest': 1, 'priest': 2, 'acolyte': 3},
        'monastery': {'monk': 5},
        'castle': {'lord': 1, 'noble': 2, 'knight': 4, 'guard': 8, 'servant': 10},
        'manor': {'noble': 2, 'servant': 4},
        'mansion': {'wealthy_merchant': 1, 'servant': 3},
        'townhouse': {'merchant': 1, 'servant': 1},
        'cottage': {'laborer': 2},
        'hovel': {'beggar': 2},
        'barracks': {'guard_captain': 1, 'guard': 10},
        'warehouse': {'merchant': 1, 'laborer': 4},
        'guild_hall': {'master_craftsman': 3, 'scribe': 1},
        'gambling_den': {'fence': 1, 'thief': 2},
        'thieves_den': {'crime_boss': 1, 'thief': 3, 'fence': 1},
        'pleasure_house': {'innkeeper': 1, 'entertainer': 4},
    }

    return building_npcs.get(building.building_type, {'laborer': 1})
