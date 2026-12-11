from boltons import strutils


def test_asciify():
    ref = 'Beyoncé'
    b = strutils.asciify(ref)
    assert len(b) == len(b)
    assert b[-1:].decode('ascii') == 'e'


def test_singularize_double_s():
    singularize = strutils.singularize
    # Words ending in a double 's' are already singular (their plurals end
    # in 'sses'), so singularize must not strip the trailing 's' and produce
    # 'glas'/'bos'/'kis'. Regression for the branch that blindly did word[:-1].
    assert singularize('glass') == 'glass'
    assert singularize('boss') == 'boss'
    assert singularize('class') == 'class'
    assert singularize('kiss') == 'kiss'
    assert singularize('address') == 'address'
    assert singularize('business') == 'business'
    # Case pattern is preserved, like the rest of singularize().
    assert singularize('Glass') == 'Glass'
    assert singularize('BOSS') == 'BOSS'
    # The real plurals of these words still singularize correctly (the 'sses'
    # -> 'ss' branch runs before the new guard, so nothing regresses).
    assert singularize('glasses') == 'glass'
    assert singularize('bosses') == 'boss'
    assert singularize('classes') == 'class'
    assert singularize('addresses') == 'address'
    # singularize() is now idempotent for these words: feeding its own output
    # back in is a no-op (previously 'Glasses' -> 'Glass' -> 'Glas').
    assert singularize(singularize('Glasses')) == 'Glass'


def test_pluralize_x():
    pluralize = strutils.pluralize
    # Words ending in 'x' take an '-es' plural, like the 's'/'ch'/'sh' cases
    # already handled; previously they wrongly got a bare 's' ('boxs').
    assert pluralize('box') == 'boxes'
    assert pluralize('fox') == 'foxes'
    assert pluralize('tax') == 'taxes'
    assert pluralize('prefix') == 'prefixes'
    # Case pattern is preserved, like the rest of pluralize().
    assert pluralize('Box') == 'Boxes'
    assert pluralize('FOX') == 'FOXES'
    # Irregular '-x' words are unaffected (handled before the rule).
    assert pluralize('ox') == 'oxen'


def test_pluralize_z():
    pluralize = strutils.pluralize
    assert pluralize('buzz') == 'buzzes'
    assert pluralize('waltz') == 'waltzes'
    assert pluralize('quiz') == 'quizzes'
    assert strutils.singularize('quizzes') == 'quiz'
