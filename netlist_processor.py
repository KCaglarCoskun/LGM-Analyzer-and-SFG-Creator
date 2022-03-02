import re

default_diode_model = {"IS": 1E-14,
                       "N": 1}

def process_netlist(netlist):
    # Read file
    get_model_information = dict()
    with open(netlist) as netfile:
        lines = netfile.readlines()

    # Delete comments
    lines = [line for line in lines if line[0] != '*']

    # Get model details
    model_lines = [line[:-1] for line in lines if line[0:6].casefold() == ".model"]
    for model_line in model_lines:
        model_data = re.split('[ (),]', model_line)[1:]
        # model_data = model_line.split()[1:]
        model_name = model_data[0]
        get_model_information[model_name] = dict()
        model_component = model_data[1]
        if model_component == "D":
            diode_model = default_diode_model.copy()
            for model_data_i in model_data:
                if "=" in model_data_i:
                    parameter_name, value = re.split('=', model_data_i)
                    diode_model[parameter_name] = float(value)
            # RS=5
            get_model_information[model_name] = diode_model.copy()

    # Assign models to elements and delete model information if applicable
    get_model_name = dict()
    ## Diodes
    i_diode_lines = [i for i, line in enumerate(lines) if line[0].casefold() == "d"]
    for i_diode_line in i_diode_lines:
        diode_line = lines[i_diode_line][:-1]
        diode_data = re.split(' ', diode_line)
        diode_name = diode_data[0]
        diode_model_name = diode_data[3]
        # Assign diode models to diodes
        get_model_name[diode_name] = diode_model_name
        # Delete diode model information for compatibility with lcapy
        new_line = " ".join(diode_data[:-1]) + "\n"
        lines[i_diode_line] = new_line

    ## Add resistors in the diode models
    

    new_netlist = "".join(lines)
    element_models = (get_model_information, get_model_name)
    return new_netlist, element_models