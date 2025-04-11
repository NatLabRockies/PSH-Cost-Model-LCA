#!/usr/bin/env python3

import argparse
import json
import jsonschema
import os

from classes.ModeledFacility import ModeledFacility

def printOutput(content, should_print_to_screen = True, output_file_path=None):
    """
    Print content to screen or file

    Parameters:
    content (dict): Data to print in JSON
    should_print_to_screen (bool): Optional. Default 'True'. Print the output to the screen
    output_file_path (string): Optional. File path to write output
    """
    if (should_print_to_screen):
        print(json.dumps(content, indent=4))
    elif (output_file_path is not None):
        try:
            with open(output_file_path, 'w') as output_file:
                json.dump(content, output_file, indent=4)
        except OSError as e:
            print("Unable to open output file: {0}".format(e.strerror))

def main():
    parser = argparse.ArgumentParser(description='Run the PSH Cost Model')
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('-f', '--file', dest='inputFile', help='The JSON file of project inputs')
    input_group.add_argument('-r', '--raw', dest='rawProjectInputs', help='Raw JSON string inputs')
    output_group = parser.add_mutually_exclusive_group(required=True)
    output_group.add_argument('-o', '--output-file', dest='outputFile', help='The file location for the output data')
    output_group.add_argument('-p', '--print-to-screen', dest='shouldPrintToScreen', help='Print the output to the screen', action='store_true')
    args = parser.parse_args()

    output_file_path = args.outputFile
    result = {
        'data': {},
        'errors': {}
    }

    current_dir = os.path.dirname(__file__)

    try:
        # Inputs from file or raw from command line.
        if (args.rawProjectInputs):
            project_inputs = json.loads(args.rawProjectInputs)
        elif (args.inputFile):
            with open(args.inputFile) as input_json:
                project_inputs = json.load(input_json)

        # Load JSON schema
        schema_path = os.path.join(current_dir, './schema/user_inputs_schema.json')
        with open(schema_path) as json_file:
            user_input_schema = json.load(json_file)
    except OSError as e:
        result['errors']['general'] = {
            'Unable to open file': e.strerror
        }
        printOutput(result, args.shouldPrintToScreen, output_file_path)
        exit()
    except json.decoder.JSONDecodeError as e:
        result['errors']['general'] = {
            'Invalid JSON': e.msg
        }
        printOutput(result, args.shouldPrintToScreen, output_file_path)
        exit()

    try:
        validator = jsonschema.Draft7Validator(user_input_schema)
        if not validator.is_valid(project_inputs):
            result['errors']['fields'] = {}
            for error in validator.iter_errors(project_inputs):
                # TODO: review deque type and see if there is a better way to check if path[1] exists
                dict_index = error.path[0]
                if (len(error.path) == 2 and isinstance(error.path[1], int)):
                    dict_index = "{0}[{1}]".format(dict_index, error.path[1])
                result['errors']['fields'][dict_index] = error.message
            printOutput(result, args.shouldPrintToScreen, output_file_path)
            exit()
    except jsonschema.exceptions.SchemaError as e:
        result['errors']['general'] = {
            'Schema Error': e.msg
        }
        printOutput(result, args.shouldPrintToScreen, output_file_path)
        exit()
    except jsonschema.exceptions.ValidationError as e:
        result['errors']['general'] = {
            'Validation Error': e.msg
        }
        printOutput(result, args.shouldPrintToScreen, output_file_path)
        exit()

    modeled_facility = ModeledFacility(project_inputs)
    try:
        modeled_facility.calculate_all_costs()
        # result['data'] = modeled_facility.get_all_ghg()
        printOutput(result, args.shouldPrintToScreen, output_file_path)
    except KeyError as e:
        result['errors']['general'] = {
            'Calculation Error': str(e)
        }
        printOutput(result, args.shouldPrintToScreen, output_file_path)
        exit()

if __name__ == '__main__':
    main()