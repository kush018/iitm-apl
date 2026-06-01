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


def remove_comments(text: str):
    """
    Removes the commented text 
    And returns the new string
    Comments always start with '#'
    '#' cannot be in the middle of a line
    """

    new_text = ""
    isComment = False
    emptyLine = True
    lineStart = 0

    # helper function. called when '\n' is encountered in the text
    # lineStart is the starting index of the line
    # i is the current index in the text
    def process_line():
        nonlocal isComment, emptyLine, lineStart, new_text
        if isComment:
            # this line was a comment, so ignore it
            pass
        else:
            # not a comment
            new_text += text[lineStart:i+1] # make sure to include the newline
        lineStart = i+1 # prepare for the next line
        isComment = False
        emptyLine = True

    for i in range(len(text)):
        if text[i] == '\n':
            process_line()
        elif text[i] == '#':
            if emptyLine:
                isComment = True
            else:
                raise RuntimeError("Cant place '#' unless it is the first non space character")
        elif not text[i].isspace():
            # is a non space character that is not a special character
            emptyLine = False

    process_line() # needs to be called once more to make sure last line is processed

    return new_text

def get_sections(text):
    """
    Returns:
    Dictionary {"INPUTS": str, "OUTPUTS": str, "GATES": str, "STIMULUS": str} 

    Goes through the whole file, looks for colons. After finding colons, looks at the word right before it, necessarily on the same line. This word will be the section name
    If no section name is found, then it raises an error
    Raises error if anything is outside the INPUTS section
    Ensures all sections are properly declared, in correct order
    """
    sections = {} # will be returned
    section_slices = {} # sections, as slices of text
    last_word_slice = (0,0) # last word encountered, as slice of text
    inside_word = False
    for i in range(len(text)):
        ch = text[i]
        if ch == '\n':
            # found a new line
            last_word_slice = (0,0) # no words found yet
            inside_word = False
        elif ch.isspace():
            inside_word = False
        elif ch == ':':
            x,y = last_word_slice
            if x == y:
                raise RuntimeError("No section name before :") 
            last_word = text[x:y]
            if last_word == "INPUTS":
                if "INPUTS" in section_slices:
                    raise RuntimeError("Redeclaration of section INPUTS not allowed")
                # ensure that, there is nothing present before INPUT section is declared
                if not (text[:x].isspace() or x == 0):
                    # if there is something before this section was declared
                    raise RuntimeError("Cannot have anything outside a section.")
                else:
                    # there is nothing before, so we can split the string
                    section_slices["INPUTS"] = (i+1, len(text))
            elif last_word == "OUTPUTS":
                if "OUTPUTS" in section_slices:
                    raise RuntimeError("Redeclaration of section OUTPUTS not allowed")
                if "INPUTS" not in section_slices:
                    raise RuntimeError("Section INPUTS should be before OUTPUTS")
                input_slice_begin = section_slices["INPUTS"][0]
                section_slices["INPUTS"] = (input_slice_begin, x)
                section_slices["OUTPUTS"] = (i+1, len(text))
            elif last_word == "GATES":
                if "GATES" in section_slices:
                    raise RuntimeError("Redeclaration of section GATES not allowed")
                if "OUTPUTS" not in section_slices:
                    raise RuntimeError("Section OUTPUTS should be before GATES")
                output_slice_begin = section_slices["OUTPUTS"][0]
                section_slices["OUTPUTS"] = (output_slice_begin, x)
                section_slices["GATES"] = (i+1, len(text))
            elif last_word == "STIMULUS":
                if "STIMULUS" in section_slices:
                    raise RuntimeError("Redeclaration of section STIMULUS not allowed")
                if "GATES" not in section_slices:
                    raise RuntimeError("Section GATES should be before STIMULUS")
                gate_slice_begin = section_slices["GATES"][0]
                section_slices["GATES"] = (gate_slice_begin, x)
                section_slices["STIMULUS"] = (i+1, len(text))
            else:
                raise RuntimeError(f"Bad section name '{last_word}'. Can only be INPUTS, OUTPUTS, GATES, STIMULUS")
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
        raise RuntimeError("All sections, INPUTS, OUTPUTS, GATES, STIMULI must be defined")
    # need to create the sections dictionary using the section slices dictionary
    for (key, value) in section_slices.items():
        x, y = value
        sections[key] = text[x:y]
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

def assert_valid_identifier(identifier):
    if len(identifier) == 0:
        raise RuntimeError("Invalid identifier. Cannot have an empty identifier")
    if identifier[0].isdigit():
        raise RuntimeError("Invalid identifier. Identifier cannot start with a digit.")
    for ch in identifier:
        if ch.isalnum() or ch == '_':
            pass
        else:
            raise RuntimeError("Invalid identifier. Must only contain alphanumeric and _ characters.")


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

    x1 = sections["INPUTS"]
    x2 = sections["OUTPUTS"]
    x3 = sections["GATES"]
    x4 = sections["STIMULUS"]

    inputs = x1.split() # can never have empty strings from split
    if len(inputs) == 0:
        raise RuntimeError("INPUTS Section is empty")
    for i in range(len(inputs)):
        assert_valid_identifier(inputs[i])
        for j in range(i):
            if inputs[i] == inputs[j]:
                raise RuntimeError("Cannot have duplicate identifiers in INPUT section")
    
    outputs = x2.split() # can never have empty strings from split()
    if len(outputs) == 0:
        raise RuntimeError("OUTPUTS Section is empty")
    for i in range(len(outputs)):
        assert_valid_identifier(outputs[i])
        for j in range(i):
            if outputs[i] == outputs[j]:
                raise RuntimeError("Cannot have duplicate identifiers in OUTPUTS section")

    gates_lines = x3.split('\n') # might have empty strings, and len of split >= 1
    gates = []
    if x3 == '' or x3.isspace():
        raise RuntimeError("GATES section is empty")
    for line in gates_lines:
        if line.isspace() or line == '':
            continue
        splitted = line.split('=')
        if len(splitted) != 2:
            raise RuntimeError("Syntax of statements in GATES section: out=GATE(in1 [,in2])")
        left = splitted[0]
        right = splitted[1]
        left_split = left.split()
        if len(left_split) != 1:
            raise RuntimeError("Syntax of statements in GATES section: out=GATE(in1 [,in2])")
        gate_out = left_split[0]
        if gate_out in inputs:
            raise RuntimeError("Gate output cannot be an input")

        for element in gates:
            if gate_out == element[0]:
                raise RuntimeError(f"Redeclaration of gate ouput {gate_out}")

        right_split = right.split('(')
        if len(right_split) != 2:
            raise RuntimeError("Syntax of statements in GATES section: out=GATE(in1 [,in2])")
        gate = right_split[0].strip()
        if gate not in ["AND", "OR", "XOR", "NOT"]:
            raise RuntimeError("Gate must be AND, OR, XOR or NOT")
        arguments = right_split[1].strip()
        if arguments[-1] != ')':
            raise RuntimeError("Syntax of statements in GATES section: out=GATE(in1 [,in2])")
        arguments = arguments[:-1]

        unary = gate == "NOT"
        arguments_split = arguments.split(',')
        n_arguments = len(arguments_split)
        if not n_arguments in [1, 2]:
            raise RuntimeError("Syntax of statements in GATES section: out=GATE(in1 [,in2])")
        if unary and n_arguments == 2:
            raise RuntimeError("Unary gate NOT cannot have 2 arguments")
        if not unary and n_arguments == 1:
            raise RuntimeError(f"Binary gate {gate} cannot have just one argument")
        
        op1_split = arguments_split[0].split()
        if len(op1_split) != 1:
            raise RuntimeError("Syntax of statements in GATES section: out=GATE(in1 [,in2])")
        op1 = op1_split[0]
        assert_valid_identifier(op1)
        if op1 == gate_out:
            raise RuntimeError("Only combinational circuits allowed")

        op2 = ""
        if not unary:
            op2_split = arguments_split[1].split()
            if len(op2_split) != 1:
                raise RuntimeError("Syntax of statements in GATES section: out=GATE(in1 [,in2])")
            op2 = op2_split[0]
            assert_valid_identifier(op2)
            if op2 == gate_out:
                raise RuntimeError("Only combinational circuits allowed")

        gates.append([gate_out, op1, gate, op2])

        if len(gates) == 0:
            raise RuntimeError("GATES section is empty")

    known = list(inputs)
    sorted_limit = 0  # gates[0:sorted_limit] is necessarily sorted
                      # gates[sorted_limit:] is the unsorted part
    while True:
        swapped_something = False

        for i in range(sorted_limit,len(gates)):
            the_gate = gates[i]
            unary = (the_gate[2] == "NOT")
            output_known = False
            op1 = the_gate[1]
            op2 = the_gate[3]
            if op1 in known:
                if unary:
                    output_known = True
                else:
                    if op2 in known: 
                        output_known = True
                    else:
                        output_known = False
            else:
                output_known = False
            
            if output_known:
                # swap gates[i] and gates[sorted_index]
                temp = gates[i]
                gates[i] = gates[sorted_limit]
                gates[sorted_limit] = temp
                known.append(the_gate[0]) # now, the output of the gate is known
                swapped_something = True
                sorted_limit += 1

        if not swapped_something:
            break

    if sorted_limit != len(gates):
        raise RuntimeError("Only combinational circuits allowed.")

    for element in outputs:
        if element not in known:
            raise RuntimeError(f"Output {element} not definined in GATES section")

    stimulus = []
    stimulus_lines = x4.split('\n')
    time_max = -1
    for line in stimulus_lines:
        line_split = line.split()
        if len(line_split) == 0:
            # empty line
            continue
        if len(line_split) != len(inputs) + 1:
            raise RuntimeError("Stimuli inputs must match number of inputs")
        numbers = []
        for word in line_split:
            try:
                numbers.append(int(word))
            except ValueError:
                raise RuntimeError("Integers only")
        time = numbers[0]
        if time > time_max:
            # we good
            pass
        else:
            # we mad now
            raise RuntimeError("Timestamps must be positive integers in strictly increasing order")

        for i in range(1, len(numbers)):
            number = numbers[i]
            if number not in [0, 1]:
                raise RuntimeError("Values for input signals should be either 0 or 1")

        stimulus.append(numbers)

        # we good
    
    return {"INPUTS": inputs, "OUTPUTS": outputs, "GATES": gates, "STIMULUS": stimulus}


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
    inputs = netlist["INPUTS"] 
    outputs = netlist["OUTPUTS"]
    gates = netlist["GATES"]
    stimulus = netlist["STIMULUS"]

    result = []

    for row in stimulus:
        stuff = {}
        resultrow = [row[0]]
        for i in range(len(inputs)):
            iword = inputs[i]
            stuff[iword] = row[i+1]
        for the_gate in gates:
            gate_out = the_gate[0]
            op1 = the_gate[1]
            gate = the_gate[2]
            op2 = the_gate[3]
            if gate == "AND":
                ans = stuff[op1]==1 and stuff[op2]==1
            elif gate == "OR":
                ans = stuff[op1]==1 or stuff[op2]==1
            elif gate == "XOR":
                ans = (stuff[op1]==1 and stuff[op2]==0) or (stuff[op1]==0 and stuff[op2]==1)
            else:
                # gate == "NOT"
                ans = stuff[op1]==0
            if ans == True:
                stuff[gate_out] = 1
            else:
                stuff[gate_out] = 0
        for output in outputs:
            resultrow.append(stuff[output])
        result.append(resultrow)

    return result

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
    json_signals = []
    inputs = netlist["INPUTS"]
    outputs = netlist["OUTPUTS"]
    stimulus = netlist["STIMULUS"]
    for i in range(len(inputs)):
        wave = ""
        current_signal = -1
        last_time = -1
        for row in stimulus:
            time = row[0]
            for _ in range(last_time+1, time):
                # extra chars
                wave += '.'
            last_time = time
            new_signal = row[i+1]
            if new_signal != current_signal:
                wave += str(new_signal)
            else:
                wave += '.'
            current_signal = new_signal
        json_signals.append(f"{{\"name\": \"{inputs[i]}\", \"wave\": \"{wave}\"}},")
    for i in range(len(outputs)):
        wave = ""
        current_signal = -1
        last_time = -1
        for row in results:
            time = row[0]
            for _ in range(last_time+1, time):
                # extra chars
                wave += '.'
            last_time = time
            new_signal = row[i+1]
            if new_signal != current_signal:
                wave += str(new_signal)
            else:
                wave += '.'
            current_signal = new_signal
        json_signals.append(f"{{\"name\": \"{outputs[i]}\", \"wave\": \"{wave}\"}},")
    # remove the last ',' from json_signals
    json_signals[-1] = json_signals[-1][:-1]

    json = "{\n \"signal\": [\n"
    for signal in json_signals:
        json += signal+"\n"
    json += "]\n}\n"

    return json


def main(argv: List[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("netlist", help=".net file path")
    ap.add_argument("--out", "-o", help="output JSON path")
    args = ap.parse_args(argv)

    # Read from the command line argument
    text = Path(args.netlist).read_text()
    newtext = remove_comments(text)
    sections = get_sections(newtext)
    netlist = get_netlist(sections)
    result = evaluate_netlist(netlist)
    js = to_wavedrom_json(netlist, result)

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
