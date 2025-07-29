#!/usr/bin/env python3

import argparse
import json
# import jsonschema
import os
from pydantic import ValidationError

# from classes.ModeledFacility import ModeledFacility
from classes.PshFacility import PshFacility
from classes.LifeCycleAssessment import LifeCycleAssessment
from classes.CostModel import CostModel
from psh_types.gen_psh_types import ModelType
# from utilities.lca_calculations import run_lca
# from utilities.cost_model_calculations import run_cost_model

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
    parser.add_argument('-g', '--get-details', dest='getDetails', help='Get basic facility details without processing models', default=False, action=argparse.BooleanOptionalAction)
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

    # try:
    #     validator = jsonschema.Draft7Validator(user_input_schema)
    #     if not validator.is_valid(project_inputs):
    #         result['errors']['fields'] = {}
    #         for error in validator.iter_errors(project_inputs):
    #             # TODO: review deque type and see if there is a better way to check if path[1] exists
    #             dict_index = error.path[0]
    #             if (len(error.path) == 2 and isinstance(error.path[1], int)):
    #                 dict_index = "{0}[{1}]".format(dict_index, error.path[1])
    #             result['errors']['fields'][dict_index] = error.message
    #         printOutput(result, args.shouldPrintToScreen, output_file_path)
    #         exit()
    # except jsonschema.exceptions.SchemaError as e:
    #     result['errors']['general'] = {
    #         'Schema Error': e.msg
    #     }
    #     printOutput(result, args.shouldPrintToScreen, output_file_path)
    #     exit()
    # except jsonschema.exceptions.ValidationError as e:
    #     result['errors']['general'] = {
    #         'Validation Error': e.msg
    #     }
    #     printOutput(result, args.shouldPrintToScreen, output_file_path)
    #     exit()

    # modeled_facility = ModeledFacility(project_inputs)
    # try:
    #     modeled_facility.calculate_all_costs()
    #     # result['data'] = modeled_facility.get_all_ghg()
    #     printOutput(result, args.shouldPrintToScreen, output_file_path)
    # except KeyError as e:
    #     result['errors']['general'] = {
    #         'Calculation Error': str(e)
    #     }
    #     printOutput(result, args.shouldPrintToScreen, output_file_path)
    #     exit()

    # print(project_inputs)
    try:
        # psh_facility = PshFacility.model_validate(project_inputs, context={})
        # psh_facility.calculate_facility_sizes()
        # project_inputs['facility'] = psh_facility
        # print(project_inputs)
        # return
        results = {}

        # lca = LifeCycleAssessment.model_validate(project_inputs, context={})
        # lca.get_results()
        # cost_model = CostModel.model_validate(project_inputs, context={})
        # cost_model.get_results()

        if (args.getDetails):
            facility = PshFacility.model_validate(project_inputs)
            results['Facility Details'] = facility.get_basic_details()
            printOutput(results)
            return

        if ModelType.lca.value in project_inputs['model_types']:
            lca = LifeCycleAssessment.model_validate(project_inputs, context={})
            results[ModelType.lca.value] = json.loads(lca.get_results())
            results['Facility Details'] = lca.get_basic_details()

        if ModelType.cost_model.value in project_inputs['model_types']:
            cost_model = CostModel.model_validate(project_inputs, context={})
            results[ModelType.cost_model.value] = json.loads(cost_model.get_results())
            if 'Facility Details' not in results:
                results['Facility Details'] = cost_model.get_basic_details()

        printOutput(results)
        # if ModelType.lca in psh_facility.model_types:
        #     output = run_lca(psh_facility)
        #     print(output)
        # elif ModelType.cost_model in psh_facility.model_types:
        #     print("running cost model")
        #     output = run_cost_model(psh_facility)
        #     print(output)
        # print(psh_facility)
        # print(json.dumps(psh_facility.model_json_schema(), indent=2))
    except ValidationError as e:
        print(e.errors())
        # printOutput(e.errors())

if __name__ == '__main__':
    main()