"""Choose a primary syllabus chapter for each written Chemistry question part."""
import re

# Prefer the task itself over background information in the question stem.
TOPICS = [
    (4, r'electrolys|electrolyt|electroplat|cathode|anode|electrode|fuel cell|electrochemical|half.equation'),
    (5, r'activation energy|exothermic|endothermic|energy (?:level|change|profile|diagram|released)|bond energ|enthalpy|heat (?:given|released|produced)|thermal energy'),
    (6, r'equilibri|reversible|oxidation (?:number|state)|redox|oxidis(?:ing|ed)|reduc(?:ing agent|ed)|rate of (?!diffusion)|reaction rate|collision|contact process|haber process|catalys|speed of (?:the )?reaction'),
    (2, r'dot.and.cross|bonding|(?:ionic|metallic|covalent|chemical) bonds?|structure and bonding|giant (?:ionic|covalent)|lattice|proton(?! (?:donor|acceptor))|nucleon|neutron|isotope|atomic number|electronic|electron (?:configuration|arrangement)|outer shell|shells? of electrons|conducts? electricity|electrical conduct|delocalised'),
    (1, r'diffus|kinetic (?:particle|theory)|(?:physical |change of |changes of )state|physical change that|arrangement.{0,35}(?:motion|movement)|movement of (?:the )?particles|(?:a |as |is )(?:solid|liquid|gas) at |sublim|gas pressure|pressure of (?:a |the )?gas|cooling curve|heating curve|condens(?:es|ation of (?:water|steam))|boils? at|gas to a liquid'),
    (12, r'chromatogra|\brf\b|test (?:for|to|and|that)|test.{0,35}(?:result|positive)|flame test|identify.{0,25}ions?|apparatus|equipment|instrument|separat(?:e|ing|ion)|distil|filtr|filtrate|burette|pipette|practical method|drying agent|observations?|what (?:would|will) (?:you|be) (?:see|observed)'),
    (3, r'\bmoles?\b|molar|relative (?:atomic|formula|molecular) mass|percentage (?:by mass|yield|purity|of)|empirical|avogadro|stoichiometr|calculate.{0,45}(?:mass|volume|concentration|amount|number|percentage)|formula of (?:the |an? )?(?:ionic |compound|ion)|state symbols?|composition by mass'),
    (11, r'organic|hydrocarbon|alkane|alkene|alkyne|alcohol|carboxyl|amino acid|ester|functional group|(?:displayed|structural|general) formula|polymer|monomer|plastics?|homologous|isomer|petroleum|cracking|ferment|saturated|bromine water|protein|ethanol|ethene|propene|propane|butane|methanol|ethanoic|nylon|terylene|addition reaction|substitution reaction'),
    (9, r'blast furnace|extract.{0,30}(?:iron|aluminium|metal)|\bore\b|bauxite|hematite|haematite|slag|rust|corro[ds]|alloy|steel|galvanis|reactivity (?:series|order)|order of reactivity|sacrificial|malleable|ductile|more reactive.{0,20}metal|properties of (?:a |the )?metal'),
    (8, r'periodic table|group (?:[iv]+|[0-9]+)\b|halogen|alkali metal|transition (?:element|metal)|noble gas|period [1-7]|trend in'),
    (10, r'fertilis|pollut|atmospher|greenhouse|global warming|climate change|acid rain|photosynth|respiration|catalytic converter|treatment of water|water treatment|drinking water|clean air|water suppl|potable|nitrogen oxides'),
    (7, r'\bph\b|neutrali[sz]|acidic|basic oxide|amphoteric|alkaline|alkali\b|indicator|proton (?:donor|acceptor)|strong acid|weak acid|soluble salt|insoluble|precipitat|salt|crystal|hydrated|anhydrous|base\b|acid'),
    (2, r'electron|atom|molecule|element|compound|mixture|diamond|graphite|silicon dioxide'),
    (6, r'oxidation|reduction|decompos|chemical change|reacts faster'),
]
TOPICS = [(chapter, re.compile(pattern)) for chapter, pattern in TOPICS]
TASK = re.compile(r'\b(?:explain|suggest|calculate|name|identify|describe|write|draw|give|deduce|state|what|which|why|define|complete|predict|determine|compare)\b')


def topic(text, options):
    for chapter, pattern in TOPICS:
        if chapter in options and pattern.search(text):
            return chapter


def choose(body, context, options, paper, skills):
    """Use the enclosing stem only for short prompts that need its context."""
    text = re.split(r'\[total|© ucles', body.lower())[0].replace('do not write in this margin', '')
    task = TASK.search(text)
    demand = text[task.start():] if task else text
    if re.search(r'\b(?:cathode|anode|electrodes?|electrolys\w*)\b', demand) and not re.search(
            r'\b(?:test for|apparatus|diagram|observation|error|improve)\b', demand):
        return 4
    if paper == 6 and skills.intersection({
            'plan', 'error', 'improvement', 'apparatus', 'readings', 'graph', 'method',
            'observations', 'identification', 'diagram'}):
        return 12
    if 'balancing' in skills:
        if re.search(r'electrode|cathode|anode|electrolys|half.equation', text):
            return 4
        return 3
    if 'calculation' in skills and 3 in options and re.search(
            r'mol|mass|concentration|volume|yield|purity|percentage', demand):
        return 3
    if re.search(r'\b(?:petroleum|fractional distillation of (?:crude oil|petroleum))\b', demand):
        return 11
    if 8 in options and "physical state" in demand and "°" not in demand:
        return 8
    if re.search(r'\b(?:diffus\w+|physical state|changes? of state)\b', demand):
        return 1
    if re.search(r'\b(?:oxidation (?:number|state)|position of equilibrium)\b', demand):
        return 6
    if re.search(r'\b(?:bond energy|activation energy|energy profile|enthalpy)\b', demand):
        return 5
    if re.search(r'\b(?:dot.and.cross|electronic configuration|structure and bonding)\b', demand):
        return 2
    if re.search(r'\b(?:empirical formula|moles? of|relative formula mass)\b', demand):
        return 3
    if re.search(r'\b(?:test for|test to identify|test and result|flame test|chromatogra\w+)\b', demand):
        return 12
    for prompt in (demand, text, context.lower()):
        match = topic(prompt, options)
        if match:
            return match
    if paper == 6:
        return 12
    if len(options) == 1:
        return next(iter(options))
