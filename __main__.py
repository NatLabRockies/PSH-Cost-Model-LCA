#!/usr/bin/env python3

import sys
import argparse
import json
from pydantic import ValidationError

from classes.PshFacility import PshFacility
from classes.LifeCycleAssessment import LifeCycleAssessment
from classes.CostModel import CostModel
from psh_types.gen_psh_types import ModelType
from psh_types.defaults_constraints import defaultsAndConstraints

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

def processErrors(errors):
    processedErrors = {}
    for error in errors:
        errorPath = '.'.join(error['loc'])
        processedErrors[errorPath] = error['msg']
    return processedErrors

def main():
    parser = argparse.ArgumentParser(description='Run the PSH Cost Model and LCA')
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('-f', '--file', dest='inputFile', help='The JSON file of project inputs')
    input_group.add_argument('-r', '--raw', dest='rawProjectInputs', help='Raw JSON string inputs')
    input_group.add_argument('--defaults-constraints', action=argparse.BooleanOptionalAction, dest='defaultsConstraints', help='Get defaults and constraints only')
    output_group = parser.add_mutually_exclusive_group(required='--defaults-constraints' not in sys.argv)
    output_group.add_argument('-o', '--output-file', dest='outputFile', help='The file location for the output data')
    output_group.add_argument('-p', '--print-to-screen', dest='shouldPrintToScreen', help='Print the output to the screen', action='store_true')
    parser.add_argument('-g', '--get-details', dest='getDetails', help='Get basic facility details without processing models', default=False, action=argparse.BooleanOptionalAction)
    args = parser.parse_args()

    output_file_path = args.outputFile
    results = {
        'data': {},
        'errors': {}
    }

    try:
        # Inputs from file or raw from command line.
        if (args.rawProjectInputs):
            project_inputs = json.loads(args.rawProjectInputs)
        elif (args.inputFile):
            with open(args.inputFile) as input_json:
                project_inputs = json.load(input_json)
    except OSError as e:
        results['errors']['general'] = {
            'Unable to open file': e.strerror
        }
        printOutput(results, args.shouldPrintToScreen, output_file_path)
        exit()
    except json.decoder.JSONDecodeError as e:
        results['errors']['general'] = {
            'Invalid JSON': e.msg
        }
        printOutput(results, args.shouldPrintToScreen, output_file_path)
        exit()

    try:
        if args.defaultsConstraints:
            printOutput(defaultsAndConstraints)
            return

        if (args.getDetails):
            facility = PshFacility.model_validate(project_inputs)
            results['data']['Facility Details'] = facility.get_basic_details()
            printOutput(results)
            return

        if ModelType.lca.value in project_inputs['model_types']:
            lca = LifeCycleAssessment.model_validate(project_inputs, context={})
            results['data'][ModelType.lca.value] = json.loads(lca.get_results())
            results['data']['Facility Details'] = lca.get_basic_details()

        if ModelType.cost_model.value in project_inputs['model_types']:
            cost_model = CostModel.model_validate(project_inputs, context={})
            results['data'][ModelType.cost_model.value] = json.loads(cost_model.get_results())
            if 'Facility Details' not in results:
                results['data']['Facility Details'] = cost_model.get_basic_details()

    except ValidationError as e:
        results['errors'] = processErrors(e.errors())
    except ZeroDivisionError as e:
        results['errors'] = { 'unknown': 'Division by 0' }

    printOutput(results, args.shouldPrintToScreen, output_file_path)

if __name__ == '__main__':
    main()