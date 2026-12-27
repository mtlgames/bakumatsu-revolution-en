"""The variable-width font hook and the other text changes to the EBOOT (docs/re/drawing.md).

The game converts each string to UTF-16, then draws and measures it character by character, every glyph in an 18x23
texture scaled by the text size. The hook marks the characters of English strings at the conversion (code 0xE000 |
size << 7 | character) and gives marked ones our glyph, drawn unscaled, and our advance. Strings with digits but no
letter ("100/100", "500両") keep the game's own look, so number columns stay aligned. Where the game places a text
after another by counting characters, the count of an English string is its width in cells (LENGTH_STUB).

Fixed fields (a name has 16 bytes) hold longer text as a 4-byte expansion code: 0x1F and three letters, an index into
a table of full strings that the conversion spells out (long_code, long_table). A lower lead byte would clash with
the game's colour code, 0x01 and a colour number up to 0x1A.
"""
import struct

import latinfont

CONVERT = 0x93C4  # (dst, src, limit): Shift-JIS to UTF-16
STRCPY = 0x137694
CONVERT_CALLS = (0x29C90, 0x2A71C, 0x2ADC0)  # measure, draw at x y, draw at a packed position
NEW_GLYPH = 0x1E64  # (font library, w, h, face, character) -> glyph object
NEW_GLYPH_CALLS = (0x2A930, 0x2AFF8)
HOOKS = (0x2AB34, 0x2B1FC, 0x2AB84, 0x2B24C, 0x29DD4)  # glyph size x2, pen advance x2, measured advance
LENGTH = 0xA2484  # the string class's length()
# the two instructions each hook replaces, as the dump has them
WAS = {0x2AB34: (0xAFC400BC, 0xAFC600C0), 0x2B1FC: (0xAFC400BC, 0xAFC600C0), 0x2AB84: (0x0216B021, 0x02809025),
       0x2B24C: (0x02609025, 0x0216B021), 0x29DD4: (0x34040000, 0x2D4A0081), LENGTH: (0x03E00008, 0x8C82000C)}
LENGTH_INSIDE = (0xA3B98, 0xA3BA4, 0xA3D04)  # its calls in the class itself, which index characters with it
WIDTH = 0x2A3D4  # (size, format, ...) -> pixels
LINES = 0x2F62C  # (text) -> its number of lines, from the raw bytes: an expansion code hides the line breaks
LINES_CALL = 0x431C8  # the skill window, which centres the description by it; every other caller has uncoded text
CELL = 12  # the narrowest cell the layouts multiply a length by (size 4); 14 at size 1, where the gap gets a bit wider
# Dialogue turns ] [ > < ) ( into colour codes: the instructions that load each to compare with. No line uses them, so
# they load a value no byte has, and English can have its brackets.
BRACKETS = range(0x3300C, 0x33024, 4)
BRACKET_WORDS = (0x340A005D, 0x340B005B, 0x3402003E, 0x3403003C, 0x340C0029, 0x340D0028)  # ] [ > < ) (
# The menus' draw method (0xA4394) copies its text into 64 bytes inside the window object, right before the colour and
# the scroll offsets, and refuses more than 128. It keeps a pointer there instead: the length test, the strcpy, and the
# instruction that hands the copy to print. The formatter's buffer behind it (0x7483C0) holds 512 bytes.
MENU_TEXT = (0xA43F8, 0xA440C, 0xA4EB4)
MENU_WORDS = {0xA43F8: 0x2AA40081, 0xA4EB4: 0x26280082}  # slti $a0, $s5, 0x81 / addiu $t0, $s1, 0x82
MENU_LIMIT = 384
KEEP_POINTER = """
    jr $ra
    sw $a1, 2($a0)              # a0 = window + 0x82
"""
# x positions moved to make room for whole words: {instruction: (its number, ours)}
PLACES = {0x72BF8: (0x8C, 0x7E),  # profile page 3: the job names, further from the icons
          0x3E0D0: (0x1E, 0x02),  # attribute window: the new element right after the arrow
          # goal, place and reward of a quest, nearer their labels: newsstand (three rows), co-op room, dungeon menu
          0x7AB74: (0x142, 0x132), 0x7ABA4: (0x142, 0x132), 0x7AC10: (0x142, 0x132),
          0x78218: (0x13D, 0x12D), 0x4EAFC: (0x137, 0x127),
          0x7A740: (0x2A, 0x22), 0x7A760: (0x74, 0x70),  # quest list: Solo/Co-op Quest, and the word Difficulty
          0x4D248: (0xDA, 0xC3),  # quest results: the heading, in the middle of its window
          0x7C354: (0x11E, 0x11A),  # shop: the price column, so that "ryo" stays inside the window
          # dojo lessons: R Fast-Forward and the square's Show/Hide Window, ending at x 475 like in the other scenes
          0x6EEC8: (433, 398), 0x6EEE4: (417, 382), 0x6EF00: (305, 270), 0x6EF1C: (289, 254)}
# gear window: the attack value 42 px after the column's start, not 4 cells (48), or it touches "Guard":
# addu $a2, $fp, $a2 becomes addiu $a2, $fp, 42
ATTACK = 0x3A174, 0x03C63021, 0x27C6002A
# "Type", the element in its brackets, "Add it?": the third piece 66 px after the second, not 3 cells (42), which is room
# for the longest element: addu $a2, $a0, $a1 becomes addiu $a2, $zero, 66
IMBUE = 0x3E570, 0x00853021, 0x24060042
# Calls of length() that centre a text, size its window or align it right, always by the menus' own cell (WIDE, at 0x98
# and 0x160 of the screens). They get the length in that cell, to the nearest: rounded up in CELL, it put the text
# up to 14 px left. Popups of the bag, synthesis, shop, storage and vault, the hero's creation, money.
WIDE = 14
CENTRED = (0x35F3C, 0x37DC8, 0x3ABE0, 0x3AC7C, 0x3CFEC, 0x3D0CC, 0x3D298, 0x3DEEC, 0x3E1A4, 0x3E3F8, 0x3E4C4, 0x3EE34,
           0x3EEA8, 0x3EFB4, 0x3F18C, 0x3FA08, 0x3FB84, 0x3FBFC, 0x3FE98, 0x3FF50, 0x40C6C, 0x40D8C, 0x41048, 0x43E38,
           0x43F1C, 0x441BC, 0x442A0, 0x6D1A8, 0x6D25C, 0x6D2E0, 0x73F14, 0x73FD8, 0x74088, 0x740F4, 0x744B8, 0x745C4,
           0x74630, 0x7C660, 0x7C7B8, 0x7C978, 0x7E4B4)
SCALES = 0x197410
STRINGS = (0x228000, 0x234000)

CONVERT_STUB = """
    addiu $sp, $sp, -0x10
    sw $ra, 0($sp)
    sw $a0, 4($sp)
    ori $t2, $zero, 0x1f
    move $t0, $a1
find:
    lbu $t1, 0($t0)
    beqz $t1, plain
    nop
    bne $t1, $t2, find
    addiu $t0, $t0, 1
    addiu $sp, $sp, -0x400      # the string holds an expansion code: spell it out on the stack
    move $t3, $sp
    addiu $t4, $sp, 0x3ff
copy:
    beq $t3, $t4, copied
    lbu $t1, 0($a1)
    beqz $t1, copied
    addiu $a1, $a1, 1
    beq $t1, $t2, code
    nop
    sb $t1, 0($t3)
    b copy
    addiu $t3, $t3, 1
code:
    lbu $t5, 0($a1)
    beqz $t5, copied
    lbu $t6, 1($a1)
    beqz $t6, copied
    lbu $t7, 2($a1)
    beqz $t7, copied
    addiu $a1, $a1, 3
    addiu $t5, $t5, -0x41
    addiu $t6, $t6, -0x41
    addiu $t7, $t7, -0x41
    sll $t5, $t5, 10
    sll $t6, $t6, 5
    or $t5, $t5, $t6
    or $t5, $t5, $t7
    sll $t5, $t5, 2
    la $t6, LONG
    addu $t5, $t5, $t6
    lw $t5, 0($t5)
    addu $t6, $t5, $t6
spell:
    beq $t3, $t4, copied
    lbu $t1, 0($t6)
    beqz $t1, copy
    addiu $t6, $t6, 1
    sb $t1, 0($t3)
    b spell
    addiu $t3, $t3, 1
copied:
    sb $zero, 0($t3)
    jal CONVERT
    move $a1, $sp
    b converted
    addiu $sp, $sp, 0x400
plain:
    jal CONVERT
    nop
converted:
    lw $a0, 4($sp)
    lw $ra, 0($sp)
    addiu $sp, $sp, 0x10
    move $t0, $a0
    move $t3, $zero             # any letter
    move $t4, $zero             # any digit
scan:
    lhu $t1, 0($t0)
    beqz $t1, scanned
    addiu $t0, $t0, 2
    ori $t5, $zero, 0xff21      # a full-width Latin letter (a typed name): draw the plain one
    subu $t2, $t1, $t5
    addiu $t6, $zero, -33       # either case
    and $t2, $t2, $t6
    sltiu $t2, $t2, 26
    beqz $t2, narrow
    ori $t5, $zero, 0xfee0
    subu $t1, $t1, $t5
    sh $t1, -2($t0)
narrow:
    ori $t2, $t1, 0x20
    addiu $t2, $t2, -0x61
    sltiu $t2, $t2, 26
    or $t3, $t3, $t2
    addiu $t2, $t1, -0x30
    sltiu $t2, $t2, 10
    b scan
    or $t4, $t4, $t2
scanned:
    bnez $t3, find_size
    nop
    bnez $t4, done
    nop
find_size:
    mfc1 $t5, $f20              # all three callers keep the text size's scale here
    la $t0, SCALES
    move $t6, $zero
size:
    lw $t1, 0($t0)
    beq $t1, $t5, sized
    addiu $t0, $t0, 4
    addiu $t6, $t6, 1
    sltiu $t2, $t6, NSIZES
    bnez $t2, size
    nop
    b done
    nop
sized:
    sll $t6, $t6, 7
    ori $t6, $t6, 0xe000
mark:
    lhu $t1, 0($a0)
    beqz $t1, done
    addiu $t2, $t1, -0x20
    sltiu $t2, $t2, 0x5f
    bnez $t2, store
    or $t2, $t1, $t6
    beqz $t3, next              # typographic marks change only beside letters
    la $t0, SPECIAL
    ori $t4, $zero, 1
special:
    lhu $t2, 0($t0)
    beqz $t2, next
    addiu $t0, $t0, 2
    bne $t2, $t1, special
    addiu $t4, $t4, 1
    addiu $t4, $t4, -1
    b store
    or $t2, $t4, $t6
store:
    sh $t2, 0($a0)
next:
    b mark
    addiu $a0, $a0, 2
done:
    jr $ra
    nop
"""

GLYPH_STUB = """
    srl $t1, $t0, 12
    ori $t2, $zero, 0xe
    beq $t1, $t2, ours
    nop
    j NEW_GLYPH
    nop
ours:
    addiu $sp, $sp, -0x10
    sw $ra, 0($sp)
    sw $t0, 4($sp)
    jal NEW_GLYPH               # character 0: a cleared texture with its palette, nothing drawn
    move $t0, $zero
    lw $t0, 4($sp)
    lw $ra, 0($sp)
    beqz $v0, end
    addiu $sp, $sp, 0x10
    lw $t1, 0($v0)
    beqz $t1, end
    addiu $t1, $t1, 0x20        # pixels follow the 16-colour palette
    andi $t0, $t0, 0x3ff
    sll $t0, $t0, 2
    la $t2, OFFSETS
    addu $t2, $t2, $t0
    lw $t2, 0($t2)
    beqz $t2, end
    nop
    la $t3, GLYPHS
    addu $t2, $t2, $t3
    lbu $t4, 0($t2)             # bytes per row
    lbu $t5, 1($t2)             # rows
    lbu $t6, 2($t2)             # first row
    addiu $t2, $t2, 4
    lw $t7, 0x10($v0)           # texture bytes per row
    mult $t6, $t7
    mflo $t6
    addu $t1, $t1, $t6
row:
    move $t0, $zero
byte:
    lbu $t3, 0($t2)
    addu $t6, $t1, $t0
    sb $t3, 0($t6)
    addiu $t0, $t0, 1
    bne $t0, $t4, byte
    addiu $t2, $t2, 1
    addiu $t5, $t5, -1
    bnez $t5, row
    addu $t1, $t1, $t7
end:
    jr $ra
    nop
"""

# $s2 = the character being drawn, $a0/$a2 = the cell, $s0/$a1 = the size on screen
RECT_STUB = """
    lhu $t3, 0($s2)
    srl $t3, $t3, 12
    addiu $t3, $t3, -0xe
    bnez $t3, keep
    nop
    move $s0, $a0
    move $a1, $a2
keep:
    sw $a0, 0xbc($fp)
    sw $a2, 0xc0($fp)
    j BACK
    nop
"""

# $s0 = the advance, $s6 = the pen, then the instruction NEXT the hook replaced (the pointer moves on)
ADVANCE_STUB = """
    lhu $a0, 0($s2)
    srl $a1, $a0, 12
    addiu $a1, $a1, -0xe
    bnez $a1, move
    andi $a0, $a0, 0x3ff
    la $a1, ADVANCES
    addu $a1, $a1, $a0
    lbu $s0, 0($a1)
move:
    addu $s6, $s0, $s6
    j BACK
    move $s2, POINTER
"""

MEASURE_STUB = """
    srl $t3, $t2, 12
    addiu $t3, $t3, -0xe
    bnez $t3, theirs
    andi $t2, $t2, 0x3ff
    la $t3, ADVANCES
    addu $t3, $t3, $t2
    j ADD
    lbu $a0, 0($t3)
theirs:
    lhu $t2, -2($s0)            # the pointer is already past the character
    move $a0, $zero
    j BACK
    sltiu $t2, $t2, 0x81
"""


# Replaces the string class's length ($a0 = the object: text pointer, ?, ?, length in characters). Some 80 layouts put
# the next text at length x cell width, so a string with a letter answers with its drawn width in cells, rounded up.
LENGTH_STUB = """
    move $a2, $a0
    lw $v0, 0xc($a0)
    lw $t0, 0($a0)
    beqz $t0, done
    ori $t3, $zero, 0x40
scan:
    lbu $t1, 0($t0)
    beqz $t1, done              # no letter: the game's own count
    addiu $t0, $t0, 1
    beq $t1, $t3, colour
    ori $t2, $zero, 0x82
    bne $t1, $t2, other
    nop
    lbu $t2, 0($t0)             # 82 60-79, 82 81-9A: a full-width letter is drawn as a letter
    addiu $t4, $t2, -0x60
    sltiu $t4, $t4, 26
    bnez $t4, letter
    addiu $t4, $t2, -0x81
    sltiu $t4, $t4, 26
    bnez $t4, letter
    nop
other:
    addiu $t2, $t1, -0x81
    sltiu $t2, $t2, 0x1f
    bnez $t2, scan              # 0x81-0x9F and 0xE0 up lead a double-byte character
    addiu $t0, $t0, 1
    addiu $t0, $t0, -1
    sltiu $t2, $t1, 0xe0
    beqz $t2, scan
    addiu $t0, $t0, 1
    addiu $t0, $t0, -1
    ori $t2, $t1, 0x20
    addiu $t2, $t2, -0x61
    sltiu $t2, $t2, 26
    beqz $t2, scan
    nop
letter:
    addiu $sp, $sp, -0x10
    sw $ra, 0($sp)
    ori $a0, $zero, 1
    la $a1, FORMAT
    jal WIDTH
    lw $a2, 0($a2)
    addiu $v0, $v0, ROUND
    ori $t0, $zero, CELL
    divu $zero, $v0, $t0
    mflo $v0
    lw $ra, 0($sp)
    jr $ra
    addiu $sp, $sp, 0x10
colour:                         # @5r, @%dr: skip to its r
    lbu $t1, 0($t0)
    beqz $t1, done
    addiu $t2, $t1, -0x72
    bnez $t2, colour
    addiu $t0, $t0, 1
    b scan
    nop
done:
    jr $ra
    nop
"""

# $a0 = a text -> its lines, counted in what an expansion code stands for ($t3 = the text to go back to after it)
LINES_STUB = """
    ori $v0, $zero, 1
    move $t3, $zero
    ori $t4, $zero, 0x1f
    ori $t5, $zero, 0x0a
count:
    lbu $t1, 0($a0)
    beqz $t1, ended
    addiu $a0, $a0, 1
    beq $t1, $t4, code
    nop
    bne $t1, $t5, count
    nop
    b count
    addiu $v0, $v0, 1
code:
    lbu $t0, 0($a0)
    lbu $t1, 1($a0)
    lbu $t2, 2($a0)
    addiu $t3, $a0, 3
    addiu $t0, $t0, -0x41
    addiu $t1, $t1, -0x41
    addiu $t2, $t2, -0x41
    sll $t0, $t0, 10
    sll $t1, $t1, 5
    or $t0, $t0, $t1
    or $t0, $t0, $t2
    sll $t0, $t0, 2
    la $t1, LONG
    addu $t0, $t0, $t1
    lw $t0, 0($t0)
    b count
    addu $a0, $t0, $t1
ended:
    beqz $t3, done
    nop
    move $a0, $t3
    b count
    move $t3, $zero
done:
    jr $ra
    nop
"""

LENGTH_ORIGINAL = """
    jr $ra
    lw $v0, 0xc($a0)
"""


def long_code(index):
    return bytes((0x1F, 0x41 + (index >> 10), 0x41 + (index >> 5 & 31), 0x41 + (index & 31)))


def long_table(texts):
    """u32 offsets from the table's start, then the NUL-terminated strings."""
    out, strings = [], bytearray()
    for raw in texts:
        out.append(4 * len(texts) + len(strings))
        strings += raw + b"\0"
    return struct.pack(f"<{len(out)}I", *out) + bytes(strings)


def install(elf, long_texts=(), moved=None, split=None):
    """Add the font, the hooks and the strings to an eboot.Eboot. long_texts: the strings behind the expansion
    codes, by index. moved: {vaddr of an EBOOT string: its new bytes}, the ones that outgrew their place.
    split: {code site: bytes}, references that get a text of their own."""
    advances, offsets, glyphs = latinfont.blob()
    special = struct.pack(f"<{len(latinfont.SPECIAL) + 1}H", *map(ord, latinfont.SPECIAL), 0)
    names = {"CONVERT": CONVERT, "NEW_GLYPH": NEW_GLYPH, "SCALES": SCALES,
             "ADVANCES": elf.add(advances), "OFFSETS": elf.add(offsets), "GLYPHS": elf.add(glyphs),
             "SPECIAL": elf.add(special)}
    if moved:
        # strings that share a lui need addresses with one upper half, before and after loading: STRINGS is that range
        elf.add(bytes(max(0, STRINGS[0] - elf.here())))
        elf.repoint({old: elf.add(raw + b"\0") for old, raw in elf.with_neighbours(moved).items()}, split or ())
        assert elf.here() <= STRINGS[1], hex(elf.here())
    for site, raw in (split or {}).items():
        elf.point(site, elf.add(raw + b"\0"))
    for site, (old, new) in PLACES.items():
        assert elf.word(site) & 0xFFFF == old, hex(site)
        elf.put(site, elf.word(site) & 0xFFFF0000 | new, "moved column")
    for (site, was, new), name in ((ATTACK, "attack value"), (IMBUE, "element question")):
        elf.put(site, new, name, was)
    names["LONG"] = elf.add(long_table(long_texts))
    convert = elf.asm(CONVERT_STUB.replace("NSIZES", str(len(latinfont.SIZES))), names)
    for site in CONVERT_CALLS:
        elf.jal(site, convert, CONVERT)
    glyph = elf.asm(GLYPH_STUB, names)
    for site in NEW_GLYPH_CALLS:
        elf.jal(site, glyph, NEW_GLYPH)

    def hook(site, source, symbols):
        elf.hook(site, elf.asm(source, symbols), WAS[site])

    rect_xy, rect_pos, advance_xy, advance_pos, measure = HOOKS
    for site in (rect_xy, rect_pos):
        hook(site, RECT_STUB, {"BACK": site + 8})
    for site, pointer in ((advance_xy, "$s4"), (advance_pos, "$s3")):
        hook(site, ADVANCE_STUB.replace("POINTER", pointer), {**names, "BACK": site + 8})
    hook(measure, MEASURE_STUB, {**names, "ADD": 0x29E0C, "BACK": measure + 8})
    for site, was in zip(BRACKETS, BRACKET_WORDS, strict=True):
        elf.put(site, was & 0xFFFF0000 | 0x7F00, "brackets", was)
    accept, copy, use = MENU_TEXT
    elf.put(accept, MENU_WORDS[accept] & 0xFFFF0000 | MENU_LIMIT + 1, "menu length", MENU_WORDS[accept])
    elf.jal(copy, elf.asm(KEEP_POINTER), STRCPY)
    elf.put(use, 0x8E280084, "menu text", MENU_WORDS[use])  # lw $t0, 0x84($s1)
    elf.jal(LINES_CALL, elf.asm(LINES_STUB, names), LINES)
    own = elf.asm(LENGTH_ORIGINAL, {})
    for site in LENGTH_INSIDE:
        elf.jal(site, own, LENGTH)
    width = {"FORMAT": elf.add(b"%s\0"), "WIDTH": WIDTH}
    hook(LENGTH, LENGTH_STUB.replace("ROUND", str(CELL - 1)).replace("CELL", str(CELL)), width)
    nearest = elf.asm(LENGTH_STUB.replace("ROUND", str(WIDE // 2)).replace("CELL", str(WIDE)), width)
    for site in CENTRED:
        elf.jal(site, nearest, LENGTH)
