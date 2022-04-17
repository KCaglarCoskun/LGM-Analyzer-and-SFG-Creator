import re

default_diode_model = {'IS': 1E-14,
                       'N': 1}

def process_netlist(netlist):
    # Read file
    get_model_information = dict()
    with open(netlist) as netfile:
        lines = netfile.readlines()

    # Delete comments
    lines = [line for line in lines if line[0] != '*']

    # Change scaling units such as µ, k, meg and the like to E-6 format
    for i, line in enumerate(lines):
        line = re.sub(r'( \d+\.?\d*)(meg|MEG)',r'\1e6'  , line)
        line = re.sub(r'( \d+\.?\d*)(k|K)'    ,r'\1e3'  , line)
        line = re.sub(r'( \d+\.?\d*)(m|M)'    ,r'\1e-3' , line)
        line = re.sub(r'( \d+\.?\d*)(u|U)'    ,r'\1e-6' , line)
        line = re.sub(r'( \d+\.?\d*)(n|N)'    ,r'\1e-9' , line)
        line = re.sub(r'( \d+\.?\d*)(p|P)'    ,r'\1e-12', line)
        line = re.sub(r'( \d+\.?\d*)(f|F)'    ,r'\1e-15', line)
        lines[i] = line
    
    # Replace operational amplifiers with voltage dependend voltage sources
    i_opamp_lines = [i for i, line in enumerate(lines) if line[0:3].casefold() == 'xop']
    for i_opamp_line in i_opamp_lines:
        opamp_line = lines[i_opamp_line][:-1]
        opamp_data = re.split(' ', opamp_line)
        opamp_name = opamp_data[0][1:]
        opamp_negative_input = opamp_data[1]
        opamp_positive_input = opamp_data[2]
        opamp_output = opamp_data[3]
        # The below gets the opamp gain information, but I set it to infinity
        opamp_model_infos = opamp_data[5:]
        for opamp_model_info in opamp_model_infos:
            if opamp_model_info[0:3].casefold() == 'aol':
                opamp_gain_str = opamp_model_info[4:]
        # opamp_gain_str = 'inf'
        # opamp_gain_str = 'A'
        e_line = f'E{opamp_name} {opamp_output} 0 {opamp_positive_input} {opamp_negative_input} {opamp_gain_str}\n'
        lines[i_opamp_line] = e_line

    # Get model details
    model_lines = [line[:-1] for line in lines if line[0:6].casefold() == '.model']
    for model_line in model_lines:
        model_data = re.split('[ (),]', model_line)[1:]
        # model_data = model_line.split()[1:]
        model_name = model_data[0]
        get_model_information[model_name] = dict()
        model_component = model_data[1]
        if model_component == 'D':
            diode_model = default_diode_model.copy()
            for model_data_i in model_data:
                if '=' in model_data_i:
                    parameter_name, value = re.split('=', model_data_i)
                    diode_model[parameter_name] = float(value)
            # RS=5
            get_model_information[model_name] = diode_model.copy()

    # Assign models to elements and delete model information if applicable
    get_model_name = dict()
    ## Diodes
    i_diode_lines = [i for i, line in enumerate(lines) if line[0].casefold() == 'd']
    for i_diode_line in i_diode_lines:
        diode_line = lines[i_diode_line][:-1]
        diode_data = re.split(' ', diode_line)
        diode_name = diode_data[0]
        diode_model_name = diode_data[3]
        # Assign diode models to diodes
        get_model_name[diode_name] = diode_model_name
        # Delete diode model information for compatibility with lcapy
        new_line = ' '.join(diode_data[:-1]) + '\n'
        lines[i_diode_line] = new_line

    ## Add resistors in the diode models
    

    new_netlist = ''.join(lines)
    element_models = (get_model_information, get_model_name)
    return new_netlist, element_models