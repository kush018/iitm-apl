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
from typing import List


def remove_comments(text: str):
    """
    Input:
    File content as a string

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
    Input:
    Returned string from remove_comments()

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
                raise RuntimeError("No section name before ':'") 
            last_word = text[x:y]
            if last_word == "INPUTS":
                if "INPUTS" in section_slices:
                    raise RuntimeError("Redeclaration of section INPUTS not allowed")
                # ensure that there is nothing present before INPUT section is declared
                if not (text[:x].isspace() or x == 0):
                    # if there is something before this section was declared
                    raise RuntimeError("Cannot have anything before INPUTS section")
                else:
                    # this slice extends till the end of the file, but it will shrink when more
                    # sections are found
                    section_slices["INPUTS"] = (i+1, len(text))
            elif last_word == "OUTPUTS":
                if "OUTPUTS" in section_slices:
                    raise RuntimeError("Redeclaration of section OUTPUTS not allowed")
                if "INPUTS" not in section_slices:
                    raise RuntimeError("Section INPUTS should be before OUTPUTS")
                # shrink input slice until the beginning of this slice
                input_slice_begin = section_slices["INPUTS"][0]
                section_slices["INPUTS"] = (input_slice_begin, x)
                # output slice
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
                raise RuntimeError(f"Bad section name '{last_word}'. Valid sections are: INPUTS, OUTPUTS, GATES, STIMULUS")
        else:
            # just a normal character
            if inside_word:
                # continuing an old word
                x,y = last_word_slice
                last_word_slice = (x, y+1)
            else:
                # new word
                last_word_slice = (i, i+1)
                inside_word = True
    if "INPUTS" in section_slices and "OUTPUTS" in section_slices and "GATES" in section_slices and "STIMULUS" in section_slices:
        # all sections are definined
        pass
    else:
        raise RuntimeError("All sections: INPUTS, OUTPUTS, GATES, STIMULUS must be defined")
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
    """
    An identifier cannot begin with a number
    It can only contain alphanumeric characters and underscores

    If it isnt a valid identifier, it will raise an error
    """
    if identifier[0].isdigit():
        raise RuntimeError(f"Invalid identifier '{identifier}'. Identifier cannot start with a digit.")
    for ch in identifier:
        if ch.isalnum() or ch == '_':
            pass
        else:
            raise RuntimeError(f"Invalid identifier '{identifier}'. Must only contain alphanumeric and _ characters.")


def get_netlist(sections):
    """
    Input:
    Returned dictionary from get_sections

    Returns:
    Dictionary {
    "INPUTS": List[str] - A list of input identifiers
    "OUTPUTS": List[str] - A list of output identifiers
    "GATES": List[List[str]] - Each operation in "GATES" is of the format:
                                [gate_out, op1, gate, op2]
                                (op2 ignored for NOT gate)
                                E.g. ["X", "A", "AND", "B"]
                                GATES is ordered so that the operation at lower index are 
                                never dependent on operations at the higher index
    "STIMULUS": List[List[int]] - Each row in "STIMULUS" is of the format:
                                [time, input1, input2, input3, ...]
    }

    INPUTS:
    Split into words. Make sure that there are no duplicates. 
    Must be a valid identifier
    Raise an error if 0 words are found.

    OUTPUTS:
    Must be a valid identifier. Make sure there is no redeclaration of any of the input names
    Make sure there are no duplicates
    Give an error if 0 words are found.

    GATES:
    Split the section into lines.
    Check each line, if the line is non empty, it must contain exactly 1 '=' sign
    Split the line, into the string before the '=' and the string after the '='
    The left side of '=' should contain exactly one valid identifier (gate_out) that is not a part of INPUTS.
    Make sure that the gate_out is never repeated 
    Make sure that every entry in the 'outputs' list is declared atleast once in gate_out
    Check the right side of '='
    Split using '('. There should be exactly one word (gate), to the left
    gate is checked to be one of 'AND', 'OR', 'NOT', 'XOR'
    Then look for ')', make sure that there is nothing on the right side of ')'
    Then, split at the ',' if required and get op1 and op2 (both must be valid identifiers)
    Make sure that neither op1 not op2 is equal to gate_out

    To reorder GATES
    Create a list 'known' = inputs.copy()
    For every operation in GATES:
        Look for operations whose all dependencies are present in known
        If such operation is found, then add gate_out to known list
        Move this operation to the sorted list
        Go to the next operation in the unsorted list
    If, nothing gets moved in an iteration, and there are still items in the unsorted list,
    that means that there is a dependency cycle

    STIMULUS:
    Split this section into lines. Split the lines into words
    Convert every word to a positive integer.
    Make sure that the time stamp, is always strictly increasing.
    All the other numbers are only either 0 or 1
    Make sure that the number of inputs match the INPUTS section
    Then, populate STIMULUS with these integer rows
    """

    inputs_section = sections["INPUTS"]
    outputs_section = sections["OUTPUTS"]
    gates_section = sections["GATES"]
    stimulus_section = sections["STIMULUS"]

    inputs = inputs_section.split() 
    if len(inputs) == 0:
        # No words present in inputs
        raise RuntimeError("INPUTS Section is empty")
    for i in range(len(inputs)):
        assert_valid_identifier(inputs[i])
        for j in range(i):
            if inputs[i] == inputs[j]:
                raise RuntimeError(f"Cannot have duplicate identifier '{inputs[i]}' in INPUT section")
    
    outputs = outputs_section.split()
    if len(outputs) == 0:
        # No words present
        raise RuntimeError("OUTPUTS Section is empty")
    for i in range(len(outputs)):
        assert_valid_identifier(outputs[i])
        for j in range(i):
            if outputs[i] == outputs[j]:
                raise RuntimeError(f"Cannot have duplicate identifier '{outputs[i]}' in OUTPUTS section")

    gates_section_lines = gates_section.split('\n') 
    gates = []
    if gates_section == '' or gates_section.isspace():
        raise RuntimeError("GATES section is empty")
    for line in gates_section_lines:
        if line.isspace() or line == '':
            # empty line
            continue
        splitted = line.split('=')
        if len(splitted) != 2:
            # if there is not exactly one '=' present in line
            raise RuntimeError("Syntax of statements in GATES section: out=GATE(in1 [,in2])")
        left = splitted[0]
        right = splitted[1]
        left_split = left.split()
        if len(left_split) != 1:
            # if there is not exactly one word present
            raise RuntimeError("Syntax of statements in GATES section: out=GATE(in1 [,in2])")
        gate_out = left_split[0]
        assert_valid_identifier(gate_out)
        if gate_out in inputs:
            raise RuntimeError(f"Gate output '{gate_out}' is an input")

        for output in gates:
            if gate_out == output[0]:
                raise RuntimeError(f"Redeclaration of gate ouput {gate_out}")

        right_split = right.split('(')
        if len(right_split) != 2:
            # if it doesnt have exactly one '('
            raise RuntimeError("Syntax of statements in GATES section: out=GATE(in1 [,in2])")
        gate = right_split[0].strip()
        if gate not in ["AND", "OR", "XOR", "NOT"]:
            raise RuntimeError(f"Bad gate '{gate}'. Gate must be AND, OR, XOR or NOT")
        arguments = right_split[1].strip() # part after the '('
        if arguments[-1] != ')':
            raise RuntimeError("Syntax of statements in GATES section: out=GATE(in1 [,in2])")
        arguments = arguments[:-1] # get rid of the ')'

        unary = gate == "NOT" # True if a unary gate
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
            raise RuntimeError("Dependency cycle in gates discovered")

        op2 = ""
        if not unary:
            op2_split = arguments_split[1].split()
            if len(op2_split) != 1:
                raise RuntimeError("Syntax of statements in GATES section: out=GATE(in1 [,in2])")
            op2 = op2_split[0]
            assert_valid_identifier(op2)
            if op2 == gate_out:
                raise RuntimeError("Dependency cycle in gates discovered")

        gates.append([gate_out, op1, gate, op2])

        if len(gates) == 0:
            raise RuntimeError("GATES section is empty")

    known = list(inputs) # IMPORTANT: is an independent copy of inputs
    sorted_limit = 0  # gates[0:sorted_limit] is the sorted part
                      # gates[sorted_limit:] is the unsorted part
    while True:
        swapped_something = False

        for i in range(sorted_limit,len(gates)):
            output = gates[i]

            gate_out = output[0]
            op1 = output[1]
            gate = output[2]
            op2 = output[3]

            unary = (gate == "NOT")
            output_known = False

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
                # swap gates[i] and gates[sorted_limit]
                temp = gates[i]
                gates[i] = gates[sorted_limit]
                gates[sorted_limit] = temp

                known.append(gate_out) # now, the output of the gate is known
                swapped_something = True
                sorted_limit += 1

        if not swapped_something:
            break

    if sorted_limit != len(gates):
        raise RuntimeError("Dependency cycle in gates discovered")

    for output in outputs:
        if output not in known:
            raise RuntimeError(f"Output {output} not definined in GATES section")

    stimulus = []
    stimulus_lines = stimulus_section.split('\n')
    previous_time = -1
    for line in stimulus_lines:
        line_split = line.split()
        if len(line_split) == 0:
            # empty line, no words
            continue
        if len(line_split) != len(inputs) + 1:
            raise RuntimeError("Stimuli inputs must match number of inputs")
        stimulus_values = []
        for word in line_split:
            try:
                stimulus_values.append(int(word))
            except ValueError:
                raise RuntimeError("Stimulus section can only contain positive integers for time and 0/1 for inputs")
        time = stimulus_values[0]
        if time > previous_time:
            # we good
            pass
        else:
            # we mad now
            raise RuntimeError("Timestamps must be positive integers in strictly increasing order")

        for i in range(1, len(stimulus_values)):
            if stimulus_values[i] not in [0, 1]:
                raise RuntimeError("Values for input signals should be either 0 or 1")

        stimulus.append(stimulus_values)

    if len(stimulus) == 0:
        raise RuntimeError("STIMULUS section is empty")

    # we done
    
    return {"INPUTS": inputs, "OUTPUTS": outputs, "GATES": gates, "STIMULUS": stimulus}


def evaluate_netlist(netlist):
    """
    Input:
    Returned value of get_netlist

    Returns:
    List[Lists[int]] - Each row is of the form [time, output1, output2, output3, ...]

    For each row in STIMULUS:
    Create results = [] as the return object
    Create a dictionary 'values' str->int, representing the values of different variables
    Use the stimulus row to set the values of all the input variables
    For each operation in 'gates' list, do: values[gate_out] = values[op1] GATE values[op2]
    After all operations are complete, go through the outputs list and append row
    [time, values[output1], values[output2], ...]
    to result
    """

    inputs = netlist["INPUTS"] 
    outputs = netlist["OUTPUTS"]
    gates = netlist["GATES"]
    stimulus = netlist["STIMULUS"]

    result = []

    for stimulusrow in stimulus:
        values = {}
        resultrow = [stimulusrow[0]] # time stamps between stimulus and result are the same
        # set input values
        for i in range(len(inputs)):
            input_ = inputs[i]
            values[input_] = stimulusrow[i+1]
        for operation in gates:
            gate_out = operation[0]
            op1 = operation[1]
            gate = operation[2]
            op2 = operation[3]
            # evaluate and store result of boolean gate
            if gate == "AND":
                ans = values[op1]==1 and values[op2]==1
            elif gate == "OR":
                ans = values[op1]==1 or values[op2]==1
            elif gate == "XOR":
                ans = (values[op1]==1 and values[op2]==0) or (values[op1]==0 and values[op2]==1)
            else:
                # gate == "NOT"
                ans = values[op1]==0
            if ans == True:
                values[gate_out] = 1
            else:
                values[gate_out] = 0

        # append outputs to result
        for output in outputs:
            resultrow.append(values[output])
        result.append(resultrow)

    return result

def to_wavedrom_json(netlist, results):
    """
    Inputs:
    Outputs of get_netlist() and evaluate_netlist()

    Returns:
    A string in JSON format, representing all the input and output signals
    This JSON string can directly be written to a file or viewed with wavedrom

    JSON File format:
    {
    "signal": [
        { "name": "A", "wave": "1..01..." },
        { "name": "B", "wave": "010...11" },
        { "name": "Y", "wave": "10.1.0.." }
    ]
    }

    Here, the '.' means no change in signal. So "A" is "11101111"

    Implementation:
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
    json = to_wavedrom_json(netlist, result)

    # Automatically generate output path from input filename
    # if not explicitly provided
    out_path = args.out
    if not out_path:
        p = Path(args.netlist)
        out_path = str(p.with_suffix(".json"))
    Path(out_path).write_text(json + "\n")
    print(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
