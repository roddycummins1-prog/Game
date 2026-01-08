"""
NPC generation system.
Creates fully detailed NPCs with stats, personalities, and backstories.
"""

from typing import Dict, Any, List, Optional
import random

from ..core.entity import Entity


class NPCGenerator:
    """
    Generates NPCs with:
    - Identity (name, age, occupation, social class)
    - Stats (D&D-style ability scores)
    - Skills and proficiencies
    - Personality and AI behavior
    - Relationships and reputation
    - Inventory and wealth
    - Schedule
    """

    def __init__(self, game: 'Game'):
        self.game = game

        # Name pools
        self.male_names = [
            'Aldric', 'Brom', 'Cedric', 'Darian', 'Edmund', 'Fendrel',
            'Gareth', 'Harald', 'Ivan', 'Jasper', 'Kael', 'Leoric',
            'Marcus', 'Nolan', 'Osric', 'Pierce', 'Quinn', 'Roland',
            'Stefan', 'Theron', 'Ulric', 'Victor', 'Willem', 'Xavier',
            'Yorick', 'Zachariah', 'Bertram', 'Conrad', 'Desmond', 'Edgar'
        ]

        self.female_names = [
            'Aelara', 'Beatrice', 'Cordelia', 'Diana', 'Eleanor', 'Fiona',
            'Gwendolyn', 'Helena', 'Isolde', 'Juliana', 'Katerina', 'Lydia',
            'Margery', 'Nadia', 'Ophelia', 'Priscilla', 'Rose', 'Seraphina',
            'Tabitha', 'Ursula', 'Violet', 'Winifred', 'Yolanda', 'Zelda',
            'Agnes', 'Bridget', 'Clara', 'Dorothy', 'Edith', 'Flora'
        ]

        self.surnames = [
            'Smith', 'Cooper', 'Fletcher', 'Miller', 'Baker', 'Carpenter',
            'Mason', 'Weaver', 'Tanner', 'Fisher', 'Hunter', 'Farmer',
            'Thatcher', 'Potter', 'Chandler', 'Ward', 'Stone', 'Wood',
            'Green', 'Brown', 'Black', 'White', 'Grey', 'Red',
            'Stern', 'Swift', 'Wise', 'Young', 'Elder', 'Strong'
        ]

        # Occupation definitions
        self.occupations = {
            'lord': {'class': 'Noble', 'title': 'Lord', 'wealth': (5000, 10000), 'stats': 'noble'},
            'lady': {'class': 'Noble', 'title': 'Lady', 'wealth': (3000, 8000), 'stats': 'noble'},
            'noble': {'class': 'Noble', 'title': 'Sir', 'wealth': (2000, 5000), 'stats': 'noble'},
            'noble_spouse': {'class': 'Noble', 'title': 'Lady', 'wealth': (1000, 3000), 'stats': 'noble'},
            'steward': {'class': 'Noble', 'title': 'Master', 'wealth': (500, 1500), 'stats': 'educated'},
            'merchant': {'class': 'Merchant', 'wealth': (500, 2000), 'stats': 'charismatic'},
            'shopkeeper': {'class': 'Merchant', 'wealth': (200, 800), 'stats': 'average'},
            'innkeeper': {'class': 'Merchant', 'wealth': (300, 1000), 'stats': 'charismatic'},
            'blacksmith': {'class': 'Artisan', 'wealth': (200, 600), 'stats': 'strong'},
            'carpenter': {'class': 'Artisan', 'wealth': (150, 500), 'stats': 'skilled'},
            'baker': {'class': 'Artisan', 'wealth': (100, 400), 'stats': 'average'},
            'butcher': {'class': 'Artisan', 'wealth': (100, 400), 'stats': 'strong'},
            'tailor': {'class': 'Artisan', 'wealth': (150, 500), 'stats': 'skilled'},
            'tanner': {'class': 'Artisan', 'wealth': (100, 400), 'stats': 'hardy'},
            'potter': {'class': 'Artisan', 'wealth': (80, 300), 'stats': 'skilled'},
            'jeweler': {'class': 'Artisan', 'wealth': (400, 1200), 'stats': 'skilled'},
            'guard': {'class': 'Commoner', 'title': 'Guardsman', 'wealth': (50, 150), 'stats': 'guard'},
            'captain': {'class': 'Commoner', 'title': 'Captain', 'wealth': (200, 500), 'stats': 'guard'},
            'high_priest': {'class': 'Noble', 'title': 'High Priest', 'wealth': (300, 800), 'stats': 'wise'},
            'priest': {'class': 'Commoner', 'title': 'Father', 'wealth': (50, 200), 'stats': 'wise'},
            'acolyte': {'class': 'Commoner', 'wealth': (20, 80), 'stats': 'average'},
            'monk': {'class': 'Commoner', 'title': 'Brother', 'wealth': (10, 50), 'stats': 'wise'},
            'commoner': {'class': 'Commoner', 'wealth': (10, 100), 'stats': 'average'},
            'servant': {'class': 'Peasant', 'wealth': (5, 50), 'stats': 'average'},
            'barmaid': {'class': 'Peasant', 'wealth': (5, 40), 'stats': 'charismatic'},
            'regular': {'class': 'Commoner', 'wealth': (20, 100), 'stats': 'average'},
            'gardener': {'class': 'Peasant', 'wealth': (10, 60), 'stats': 'average'},
            'apprentice': {'class': 'Commoner', 'wealth': (5, 30), 'stats': 'average', 'age_range': (14, 20)},
            'dockworker': {'class': 'Commoner', 'wealth': (20, 80), 'stats': 'strong'},
            'fishmonger': {'class': 'Commoner', 'wealth': (50, 200), 'stats': 'average'},
            'sailor': {'class': 'Commoner', 'wealth': (30, 150), 'stats': 'hardy'},
            'shipwright': {'class': 'Artisan', 'wealth': (200, 600), 'stats': 'skilled'},
            'gravedigger': {'class': 'Peasant', 'wealth': (20, 80), 'stats': 'hardy'},
            'beggar': {'class': 'Beggar', 'wealth': (0, 10), 'stats': 'poor'},
            'thief': {'class': 'Outcast', 'wealth': (50, 300), 'stats': 'rogue'},
            'fence': {'class': 'Outcast', 'wealth': (100, 500), 'stats': 'charismatic'},
            'gambler': {'class': 'Commoner', 'wealth': (50, 500), 'stats': 'charismatic'},
            'thug': {'class': 'Outcast', 'wealth': (30, 150), 'stats': 'strong'},
            'shady_innkeeper': {'class': 'Commoner', 'wealth': (100, 400), 'stats': 'charismatic'},
        }

        # Personality traits by archetype
        self.personality_archetypes = {
            'noble': ['ambitious', 'proud', 'cultured'],
            'guard': ['brave', 'loyal', 'disciplined'],
            'merchant': ['greedy', 'shrewd', 'social'],
            'artisan': ['hardworking', 'skilled', 'patient'],
            'priest': ['pious', 'wise', 'compassionate'],
            'rogue': ['cunning', 'opportunistic', 'secretive'],
            'commoner': ['humble', 'hardworking', 'content'],
        }

    def generate(self, occupation_type: str, work_location_id: str) -> Entity:
        """Generate an NPC of a specific occupation type."""
        occ_data = self.occupations.get(occupation_type, self.occupations['commoner'])

        # Create entity
        npc = self.game.entities.create('npc')

        # Determine gender
        gender = random.choice(['male', 'female'])

        # Generate name
        if gender == 'male':
            first_name = random.choice(self.male_names)
        else:
            first_name = random.choice(self.female_names)
        surname = random.choice(self.surnames)

        # Determine age
        age_range = occ_data.get('age_range', (20, 60))
        age = random.randint(*age_range)

        # Create identity component
        from ..components.identity import IdentityComponent
        identity = IdentityComponent(
            name=first_name,
            surname=surname,
            title=occ_data.get('title', ''),
            gender=gender,
            age=age,
            social_class=occ_data['class'],
            occupation=occupation_type.replace('_', ' ').title()
        )
        npc.add_component('identity', identity)

        # Create stats
        from ..components.stats import StatsComponent, SkillsComponent, CharacterClassComponent
        stats = self._generate_stats(occ_data.get('stats', 'average'))
        npc.add_component('stats', stats)

        skills = self._generate_skills(occupation_type)
        npc.add_component('skills', skills)

        char_class = CharacterClassComponent(
            background=occupation_type.replace('_', ' ').title()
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
            height=random.randint(150, 190) if gender == 'male' else random.randint(145, 175),
            weight=random.randint(60, 90) if gender == 'male' else random.randint(50, 75),
            health=random.randint(8, 12) + stats.constitution_mod,
            max_health=10 + stats.constitution_mod
        )
        npc.add_component('physical', physical)

        location = LocationComponent(
            current_location_id=work_location_id,
            work_location_id=work_location_id,
            home_location_id=work_location_id  # Will be updated
        )
        npc.add_component('location', location)

        # Create social components
        from ..components.social import RelationshipComponent, ReputationComponent
        relationships = RelationshipComponent()
        npc.add_component('relationship', relationships)

        reputation = ReputationComponent(
            general_reputation=50 + random.randint(-10, 20)
        )
        npc.add_component('reputation', reputation)

        # Create AI component
        from ..components.ai import AIComponent, ScheduleComponent
        personality = self._get_personality(occupation_type, occ_data['class'])
        ai = AIComponent(
            personality_traits=personality,
            morale=50 + random.randint(-10, 20),
            bravery=50 + random.randint(-20, 20),
            aggression=30 + random.randint(-20, 20)
        )
        npc.add_component('ai', ai)

        # Create schedule
        schedule = self._generate_schedule(occupation_type, work_location_id)
        npc.add_component('schedule', schedule)

        # Add tags based on occupation
        npc.add_tag(occ_data['class'].lower())
        npc.add_tag(occupation_type)

        return npc

    def _generate_stats(self, stat_type: str) -> 'StatsComponent':
        """Generate stats based on archetype."""
        from ..components.stats import StatsComponent

        base_stats = {
            'strength': 10, 'dexterity': 10, 'constitution': 10,
            'intelligence': 10, 'wisdom': 10, 'charisma': 10
        }

        modifiers = {
            'noble': {'intelligence': 2, 'charisma': 3, 'wisdom': 1},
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
            base_stats[stat] += mod + random.randint(-1, 1)

        # Clamp values
        for stat in base_stats:
            base_stats[stat] = max(3, min(18, base_stats[stat]))

        return StatsComponent(**base_stats)

    def _generate_skills(self, occupation_type: str) -> 'SkillsComponent':
        """Generate skill proficiencies based on occupation."""
        from ..components.stats import SkillsComponent

        skills = SkillsComponent()

        occupation_skills = {
            'guard': ['athletics', 'intimidation', 'perception'],
            'captain': ['athletics', 'intimidation', 'insight', 'persuasion'],
            'merchant': ['persuasion', 'insight', 'deception'],
            'thief': ['stealth', 'sleight_of_hand', 'deception', 'perception'],
            'priest': ['religion', 'insight', 'persuasion', 'medicine'],
            'noble': ['history', 'persuasion', 'insight'],
            'blacksmith': ['athletics', 'perception'],
            'innkeeper': ['persuasion', 'insight', 'perception'],
        }

        for skill in occupation_skills.get(occupation_type, []):
            skills.add_proficiency(skill)

        return skills

    def _get_personality(self, occupation_type: str, social_class: str) -> List[str]:
        """Get personality traits based on occupation and class."""
        traits = []

        # Base traits from class
        class_archetypes = {
            'Noble': 'noble',
            'Merchant': 'merchant',
            'Artisan': 'artisan',
            'Commoner': 'commoner',
            'Peasant': 'commoner',
            'Beggar': 'commoner',
            'Outcast': 'rogue'
        }

        archetype = class_archetypes.get(social_class, 'commoner')
        base_traits = self.personality_archetypes.get(archetype, [])
        traits.extend(base_traits[:2])  # Take first two

        # Add occupation-specific traits
        if 'guard' in occupation_type or 'captain' in occupation_type:
            traits.append('disciplined')
        elif 'priest' in occupation_type or 'monk' in occupation_type:
            traits.append('pious')
        elif 'thief' in occupation_type:
            traits.append('cunning')

        # Add a random trait
        random_traits = ['honest', 'deceitful', 'brave', 'cowardly', 'kind', 'cruel',
                        'generous', 'greedy', 'patient', 'impatient', 'curious', 'suspicious']
        traits.append(random.choice(random_traits))

        return list(set(traits))[:4]  # Unique traits, max 4

    def _generate_schedule(self, occupation_type: str, work_location_id: str) -> 'ScheduleComponent':
        """Generate a daily schedule based on occupation."""
        from ..components.ai import ScheduleComponent

        # Most workers have a standard schedule
        if occupation_type in ['guard', 'captain']:
            return ScheduleComponent.create_guard_schedule(work_location_id, work_location_id)
        elif occupation_type in ['noble', 'lord', 'lady']:
            return ScheduleComponent.create_noble_schedule(work_location_id)
        else:
            return ScheduleComponent.create_worker_schedule(work_location_id, work_location_id)
