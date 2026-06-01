"""Tiny combinational logic simulator producing WaveDrom JSON.

Usage:
  python digitalsim.py path/to/circuit.net [--out out.json]

Input format sections (fixed order): INPUTS, OUTPUTS, GATES, STIMULUS.
Gates: OUT = AND(A, B) | OR(A, B) | XOR(A, B) | NOT(A)

Note: this template file uses the `argparse` module to get arguments
from the command line.  You are expected to retain this part of it
to make testing easier.  The function calls given in the `main` function
are only suggestions, and you can rename them or create others as long
as the interface to the outside world does not change.

This may make it a bit harder to run purely from an editor like VSCode. 
However, in practice you almost never run code directly from an editor,
so this is something you need to be able to handle anyway.
"""

import sys
import argparse
from pathlib import Path
from typing import Tuple, List

"""
Use a custom exception to handle parsing errors
"""
class ParsingError(Exception):
    def __init__(self, message, loc):
        # use -1 for no location or "free" location
        super().__init__(message)
        self.loc = loc

    def __str__(self):
        base = super().__str__()
        return f"{base} Location: {self.loc}"

"""
Note that, here in every string, there will be a map to the original indices where they came from
as a list of indices, cmap
"""

def remove_comments(text: str) -> Tuple[str, List[int]]:
    """
    Removes the commented text 
    And returns the new string, along with the cmap
    Raises error if # is present in a place where it shouldn't be. 
    It is not permitted after a non space character in a line
    """


    new_text = ""
    cmap = []
    isComment = False
    emptyLine = True
    lineStart = 0

    def process_line():
        nonlocal isComment, emptyLine, lineStart, cmap, new_text
        # process this line
        if isComment:
            # this line was a comment, so ignore it
            pass
        else:
            # not a comment
            new_text += text[lineStart:i+1] # make sure to include the newline
            cmap += [_ for _ in range(lineStart, i+1)]
        lineStart = i+1
        isComment = False
        emptyLine = True

    for i in range(len(text)):
        if text[i] == '\n':
            process_line()
        elif text[i] == '#':
            if emptyLine:
                isComment = True
            else:
                raise ParsingError("Cant place '#' unless it is the first non space character", i)
        elif not text[i].isspace():
            # is a non space character that is not a special character
            emptyLine = False

    process_line()

    return (new_text, cmap)

def get_sections(text, cmap):
    """
    Returns:
    Dictionary {"INPUTS":(str, cmap), "OUTPUTS":(str, cmap), "GATES":(str, cmap),
      "STIMULUS":(str,cmap)} 
    Goes through the whole file, looks for colons. After finding colons, looks at the word right before it, necessarily on the same line. This can be separated by space, tab. 
    If no section name is found on the same line, then it must raise an error
    Must raise an error if something is written in the file, that is definined outside of a valid section
    Must raise error if sections are not present in the correct order
    Must raise error if sections are declared multiple times
    Must raise error for bad section names
    Must raise error if a section is not declared at all
    """
    sections = {}
    section_slices = {}
    last_word_slice = (0,0) 
    inside_word = False
    for i in range(len(text)):
        ch = text[i]
        if ch == '\n':
            last_word_slice = (0,0) # an empty slice
            inside_word = False
        elif ch.isspace():
            inside_word = False
        elif ch == ':':
            x,y = last_word_slice
            if x == y:
                raise ParsingError("No section name before :", cmap[i]) 
            last_word = text[x:y]
            if last_word == "INPUTS":
                if "INPUTS" in section_slices:
                    raise ParsingError("Redeclaration of section INPUTS not allowed", cmap[i])
                # ensure that, there is nothing present before INPUT section is declared
                if not (text[:x].isspace() or x == 0):
                    # if there is something before this section was declared
                    raise ParsingError("Cannot have anything outside a section.", cmap[i])
                else:
                    # there is nothing before, so we can split the string
                    section_slices["INPUTS"] = (i+1, len(text))
            elif last_word == "OUTPUTS":
                if "OUTPUTS" in section_slices:
                    raise ParsingError("Redeclaration of section OUTPUTS not allowed", cmap[i])
                if "INPUTS" not in section_slices:
                    raise ParsingError("Section INPUTS should be before OUTPUTS", cmap[i])
                input_slice_begin = section_slices["INPUTS"][0]
                section_slices["INPUTS"] = (input_slice_begin, x)
                section_slices["OUTPUTS"] = (i+1, len(text))
            elif last_word == "GATES":
                if "GATES" in section_slices:
                    raise ParsingError("Redeclaration of section GATES not allowed", cmap[i])
                if "OUTPUTS" not in section_slices:
                    raise ParsingError("Section OUTPUTS should be before GATES", cmap[i])
                output_slice_begin = section_slices["OUTPUTS"][0]
                section_slices["OUTPUTS"] = (output_slice_begin, x)
                section_slices["GATES"] = (i+1, len(text))
            elif last_word == "STIMULUS":
                if "STIMULUS" in section_slices:
                    raise ParsingError("Redeclaration of section STIMULUS not allowed", cmap[i])
                if "GATES" not in section_slices:
                    raise ParsingError("Section GATES should be before STIMULUS", cmap[i])
                gate_slice_begin = section_slices["GATES"][0]
                section_slices["GATES"] = (gate_slice_begin, x)
                section_slices["STIMULUS"] = (i+1, len(text))
            else:
                raise ParsingError(f"Bad section name '{last_word}'. Can only be INPUTS, OUTPUTS, GATES, STIMULUS", cmap[i])
        else:
            # just a normal character
            if inside_word:
                x,y = last_word_slice
                last_word_slice = (x, y+1)
            else:
                last_word_slice = (i, i+1)
                inside_word = True
    # make sure that all the sections are defined atleast once
    if "INPUTS" in section_slices and "OUTPUTS" in section_slices and "GATES" in section_slices and "STIMULUS" in section_slices:
        pass
    else:
        raise ParsingError("All sections, INPUTS, OUTPUTS, GATES, STIMULI must be defined", -1)
    # need to create the sections dictionary using the section slices dictionary
    for (key, value) in section_slices.items():
        x, y = value
        sections[key] = (text[x:y], cmap[x:y])
    return sections

"""
Netlist datastructure
Dictionary {
    "INPUTS": list of strings
    "OUTPUTS": list of strings
    "GATES": list of [output, op1, gate, op2], where all elements are strings
    note that for unary operands, op2 will be ignored
    Notes that the order of the elements in GATES, is such that it can be blindly calculated in
    that order
    "STIMULUS": list of list of ints
}
"""

def assert_valid_identifier(identifier, cmap):
    """
    Should not start with a number, only contains alphanumeric characters and an underscore
    Should not contain any spaces or other special characters
    Should not be any of these keywords:
    AND OR NOT XOR INPUTS OUTPUTS GATES STIMULUS 
    """
    keywords = ["AND", "OR", "NOT", "XOR", "INPUTS", "OUTPUTS", "GATES", "STIMULUS"]
    if identifier in keywords:
        raise ParsingError("Identifier cannot be a keyword.", cmap[0])
    if identifier[0].isdigit():
        raise ParsingError("Identifier cannot start with a number", cmap[0])
    for i in range(len(identifier)):
        if identifier[i].isalnum() or identifier[i] == '_':
            pass
        else:
            raise ParsingError("Identifier must only contain alphanumeric and _ characters.", cmap[i])

def get_netlist(sections):
    """
    Should return a netlist datastructure with the above format. Takes in the return value of the
    fuction get_sections, which is a dictionary of all the sections

    INPUTS:
    Split into words by newline, spaces or tabs, must be a valid identifier. Make sure that there are no duplicates. If no error is raised, then 
    put the words into a list of strings in that exact same order.
    Give an error if no words are found.
    OUTPUTS:
    Must be a valid identifier. Make sure there is no redeclaration of any of the input names
    Give an error if no words are found.
    GATES:
    Split the section into lines.
    Check each line, if the line is non empty, it must contain an '=' sign somewhere
    Split each line, into the string before the '=' and the string after the '='
    Make sure that there is atleast one non-empty line.
    No line, should have more than one '='
    The left side of '=' should not contain more than one word. It should contain exactly one word.
    Make sure that the word is a valid identifier. 
    Make sure that the left word is not a part of the INPUTS list.
    Make sure that the left word is never repeated on the left side
    Make sure that every entry in the 'outputs' list is declared atleast once
    this left word now becomes list[0]
    Check the right side of '='
    Split using '(' and check for the word. there should be exactly one word, no more, no less
    This word is checked to be one of 'AND', 'OR', 'NOT', 'XOR'
    If '(' does not exist, then raise an error
    Then look for ')', make sure that there is nothing on the right side of ')'
    Look at the string in between the parenthesis
    If the gate is 'AND', 'OR' or 'XOR', then look for a ',' and make sure exactly one ',' is
    present
    Else, make sure that the ',' is not there 
    Look at the strings to the left and right of the ',' 
    Make sure that there is exactly one space or tab separated word
    Then make sure that the word is a valid identifier, by using the is_valid_identifier() function
    Then store all the arguments in the gates[] list 
    Make sure that none of the arguments of the gate are the same as the output of the gate

    Filter out the dependencies and make sure that they are all ordered correctly.
    Create a list of variables called 'known' = []
    This list, 'known' is initially populated with INPUTS
    Go through all the entries in the 'gates' list
    Look for outputs whose all dependencies are known
    For each output like this, add it to the known list
    Then add these gates to the new, sorted 'gates' list
    Remove those gates from the unsorted list
    Now, go through the list again, and repeat the process until the list clears.
    If, in any iteration, nothing gets cleared, that means that there is a cycle
    Error message: print the sorted list and unsorted list to show the user
    If the full list becomes empty, we are good

    STIMULUS:
    Split this section into lines
    split the lines into space or tab separated words
    If a line has no words, ignore it
    Make sure that the first word, the time stamp, must be all integers and must be in strictly increasing order.
    Then make sure that all the other numbers contain the correct number of inputs.
    Make sure that all the other numbers are only either 0 or 1
    Then, populate the the stimulus list
    Times should be always non negative
    Raise errors for bad situations.
    """

    x1, y1 = sections["INPUTS"]
    x2, y2 = sections["OUTPUTS"]
    x3, y3 = sections["GATES"]
    x4, y4 = sections["STIMULUS"]

    inputs = []
    word_start = 0
    word_end = 0
    inside_word = False
    for i in len(x1):
        if x1[i].isspace():
            if inside_word:
                # a word has just ended
                word = x1[word_start: word_end]
                if word in ["AND", "OR", "XOR", "NOT", "INPUTS", "OUTPUTS", "GATES", "STIMULUS"]:
                    raise ParsingError("Identifier cannot be a keyword.", y1[i-1])
                if word in inputs:
                    raise ParsingError(f"Identifier '{word}' cannot be repeated.", y1[i-1])
                inputs.append(word)
            inside_word = False
        else:
            if not (x1[i].isalnum() or x1[i] == '_'):
                raise ParsingError("Identifier cannot have a character other than alphanumeric and _ characters", y1[i])
            if inside_word:
                word_end += 1
            else:
                # a new word is started
                if x1[i].isdigit():
                    raise ParsingError("Identifier cannot start with a digit.", y1[i])
                word_start = i
                word_end = i+1
            inside_word = True
    if inside_word:
        # a word has just ended
        word = x1[word_start: word_end]
        if word in ["AND", "OR", "XOR", "NOT", "INPUTS", "OUTPUTS", "GATES", "STIMULUS"]:
            raise ParsingError("Identifier cannot be a keyword.", y1[i-1])
        if word in inputs:
            raise ParsingError(f"Identifier '{word}' cannot be repeated.", y1[i-1])
        inputs.append(word)
    if len(inputs) == 0:
        raise ParsingError("No entries in INPUTS section.", y1[i-1])
    

    outputs = []
    word_start = 0
    word_end = 0
    inside_word = False
    for i in len(x2):
        if x2[i].isspace():
            if inside_word:
                # a word has just ended
                word = x2[word_start: word_end]
                if word in ["AND", "OR", "XOR", "NOT", "INPUTS", "OUTPUTS", "GATES", "STIMULUS"]:
                    raise ParsingError("Identifier cannot be a keyword.", y2[i-1])
                if word in outputs:
                    raise ParsingError(f"Identifier '{word}' cannot be repeated.", y2[i-1])
                if word in inputs:
                    raise ParsingError(f"Identifer '{word}' has already been defined in INPUTS.", y2[i-1])
                outputs.append(word)
            inside_word = False
        else:
            if not (x2[i].isalnum() or x2[i] == '_'):
                raise ParsingError("Identifier cannot have a character other than alphanumeric and _ characters", y2[i])
            if inside_word:
                word_end += 1
            else:
                # a new word is started
                if x2[i].isdigit():
                    raise ParsingError("Identifier cannot start with a digit.", y2[i])
                word_start = i
                word_end = i+1
            inside_word = True
    if inside_word:
        # a word has just ended
        word = x2[word_start: word_end]
        if word in ["AND", "OR", "XOR", "NOT", "INPUTS", "OUTPUTS", "GATES", "STIMULUS"]:
            raise ParsingError("Identifier cannot be a keyword.", y2[i-1])
        if word in inputs:
            raise ParsingError(f"Identifier '{word}' cannot be repeated.", y2[i-1])
        inputs.append(word)
    if len(inputs) == 0:
        raise ParsingError("No entries in OUTPUTS section.", y2[i-1])
    

    gates_lines = []
    gates_lines_cmap = []
    line_start = 0
    line_end = 0
    in_line = False    
    for i in range(x3):
        if x3[i] == '\n':
            if in_line:
                # add the line
                gates_lines.append(x3[line_start: line_end])
                gates_lines_cmap.append(y3[line_start: line_end])
            in_line = False
        else:
            if in_line:
                line_end += 1
            else:
                line_start = i
                line_end = i+1
            in_line = True
    if in_line:
        # add the line
        gates_lines.append(x3[line_start: line_end])
        gates_lines_cmap.append(y3[line_start: line_end])

    gates = []
    """
    "GATES": list of [output, op1, gate, op2], where all elements are strings
    note that for unary operands, op2 will be ignored
    Notes that the order of the elements in GATES, is such that it can be blindly calculated in
    that order
    """
    for i in range(len(gates_lines)):
        line = gates_lines[i]
        line_cmap = gates_lines_cmap[i]
        equals_point = -1
        empty = True
        for j in range(len(line)):
            if not line[j].isspace():
                empty = False
            if line[j] == '=':
                if equals_point == -1:
                    equals_point = i
                else:
                    raise ParsingError("Cannot have two '=' in a statement", line_cmap[j])
        if empty:
            continue
        if equals_point == -1:
            raise ParsingError("No '=' found in the statement", line_cmap[-1])
        
        left = line[:equals_point]
        left_cmap = line_cmap[:equals_point]

        word_begin = 0
        word_end = 0
        in_word = False
        word_found = False
        result = ""
        # [result, op1, gate, op2]
        for i in range(len(left)):
            ch = left[i]
            if ch.isspace():
                if in_word:
                    result = left[word_begin: word_end]
                    word_found = True
                    if result in inputs:
                        raise ParsingError("Left of '=' cannot have an input", left_cmap[i])
                in_word = False
            else:
                # non space character
                if word_found:
                    # word is already there
                    raise ParsingError("Cannot have two identifiers before '=' sign", left_cmap[i])
                if in_word:
                    word_end += 1
                else:
                    if ch.isdigit():
                        raise ParsingError("identifier cannot start with a digit", left_cmap[i])
                    if ch.isalnum() or ch == '_':
                        # we good
                        pass
                    else:
                        # we mad now
                        raise ParsingError("identifier can only have alphanumeric or _ chars", left_cmap[i])
                    word_begin = i
                    word_end = i+1
                in_word = True
        if in_word:
            result = left[word_begin: word_end]
            word_found = True
            if result in inputs:
                raise ParsingError("Left of '=' cannot have an input", left_cmap[-1])
        if not word_found:
            raise ParsingError("Must have an identifier as result of '=' sign on left", left_cmap[-1])

        right = line[equals_point+1:]
        right_cmap = line_cmap[equals_point+1:]
        
        opening_parenthesis_point = -1
        for i in range(len(right)):




"""
Netlist datastructure
Dictionary {
    "INPUTS": list of strings
    "OUTPUTS": list of strings
    "GATES": list of [output, op1, gate, op2], where all elements are strings
    note that for unary operands, op2 will be ignored
    Notes that the order of the elements in GATES, is such that it can be blindly calculated in
    that order
    "STIMULUS": list of list of ints
}
"""

def evaluate_netlist(netlist):
    """
    Create a dictionary values
    For each list in STIMULUS list:
    set the values of the given inputs in the dictionary 'values' using the list 'inputs'
    then, for each gate in 'gates' list, go through every output, set the dictionary key:value pair
    string:int pair 
    then, return the following:
    list of lists
    [time, 1/0, 1/0, ...] for all outputs in the order of the 'outputs' list.
    """
    pass

def to_wavedrom_json(netlist, results):
    """
    Main focus here, is the stimulus list

    JSON File format:
    {
    "signal": [
        { "name": "A", "wave": "0110" },
        { "name": "B", "wave": "0011" },
        { "name": "Y", "wave": "0010" }
    ]
    }

    create a list of strings 'json_signals' of the form "{"name": "A", "wave": "01.0"}"
    for every input in 'inputs' list, start building a wave string:
    then, go through every row in stimuli list
    assume the first character is at time t=0 then, keep on doing the things.
    then generate the final string corresponding to the input and add it to the 
    'json_signals' list. Then, for each signal in json_signals, build the full json string,
    and return it.
    """
    pass

def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("netlist", help=".net file path")
    ap.add_argument("--out", "-o", help="output JSON path")
    args = ap.parse_args(argv)

    # Read from the command line argument
    text = Path(args.netlist).read_text()
    nl = parse_netlist(text)
    waves = simulate(nl)
    js = to_wavedrom_json(nl, waves)

    # Automatically generate output path from input filename
    # if not explicitly provided
    out_path = args.out
    if not out_path:
        p = Path(args.netlist)
        out_path = str(p.with_suffix(".json"))
    Path(out_path).write_text(js + "\n")
    print(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
