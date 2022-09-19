import re
import sympy

default_diode_model = {'IS': 1E-14,
                       'N': 1}
default_mosfet_model = {'LEVEL': 1,
                       'KP': 2E-5,
                       'LAMBDA': 0,
                       'VTO': 0,}

def process_netlist(netlist):
    # Read file
    get_model_information = dict()
    with open(netlist) as netfile:
        lines = netfile.readlines()

    # Delete comments
    lines = [line for line in lines if line[0] != '*']

    # Change scaling units such as µ, k, meg and the like to E-6 format
    for i, line in enumerate(lines):
        line = re.sub(r'( \d+\.?\d*)(meg|MEG|Meg)',r'\1e6'  , line)
        line = re.sub(r'( \d+\.?\d*)(k|K)'        ,r'\1e3'  , line)
        line = re.sub(r'( \d+\.?\d*)(m|M)'        ,r'\1e-3' , line)
        line = re.sub(r'( \d+\.?\d*)(u|U)'        ,r'\1e-6' , line)
        line = re.sub(r'( \d+\.?\d*)(n|N)'        ,r'\1e-9' , line)
        line = re.sub(r'( \d+\.?\d*)(p|P)'        ,r'\1e-12', line)
        line = re.sub(r'( \d+\.?\d*)(f|F)'        ,r'\1e-15', line)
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
        # The below gets the opamp gain information
        # I previously tried to set gain to 'inf', but it creates problems with simplification
        opamp_model_infos = opamp_data[5:]
        for opamp_model_info in opamp_model_infos:
            if opamp_model_info[0:3].casefold() == 'aol':
                opamp_gain_str = opamp_model_info[4:]
        e_line = f'E{opamp_name} {opamp_output} 0 {opamp_positive_input} {opamp_negative_input} {opamp_gain_str}\n'
        lines[i_opamp_line] = e_line

    # Get model details
    model_lines = [line[:-1] for line in lines if line[0:6].casefold() == '.model']
    for model_line in model_lines:
        model_data = re.split('[ (),]', model_line)[1:] # gets rid of .model
        # model_data = model_line.split()[1:]
        model_name = model_data[0]
        get_model_information[model_name] = dict()
        model_component = model_data[1]
        if model_component == 'D':
            diode_model = default_diode_model.copy()
            for model_data_i in model_data:
                if '=' in model_data_i:
                    parameter_name, value = re.split('=', model_data_i)
                    try:
                        diode_model[parameter_name] = float(value)
                    except:
                        diode_model[parameter_name] = sympy.S(value)
            # RS=5
            get_model_information[model_name] = diode_model.copy()
        elif model_component in {'NMOS','PMOS'}:
            mosfet_model = default_mosfet_model.copy()
            mosfet_model['Type'] = model_component
            for model_data_i in model_data:
                if '=' in model_data_i:
                    parameter_name, value = re.split('=', model_data_i)
                    try:
                        mosfet_model[parameter_name] = float(value)
                    except:
                        mosfet_model[parameter_name] = sympy.S(value)
            get_model_information[model_name] = mosfet_model.copy()
        elif model_component in {'SW'}:
            switch_model = dict()
            for model_data_i in model_data:
                if '=' in model_data_i:
                    parameter_name, value = re.split('=', model_data_i)
                    try:
                        switch_model[parameter_name] = float(value)
                    except:
                        switch_model[parameter_name] = sympy.S(value)
            get_model_information[model_name] = switch_model.copy()

    # Assign models to elements and delete model information if applicable
    get_model_name = dict()
    ## Diodes
    i_diode_lines = [i for i, line in enumerate(lines) if line[0].casefold() == 'd']
    for i_diode_line in i_diode_lines:
        diode_line = lines[i_diode_line][:-1] # get line but discard newline character at the end
        diode_data = re.split(' ', diode_line)
        diode_name = diode_data[0]
        diode_model_name = diode_data[3]
        # Assign diode models to diodes
        get_model_name[diode_name] = diode_model_name
        # Delete data that is unsupported by lcapy
        del diode_data[3] # Delete diode model information
        # Recreate diode line
        lines[i_diode_line] = ' '.join(diode_data) + '\n'
    ## Mosfets
    i_mosfet_lines = [i for i, line in enumerate(lines) if line[0].casefold() == 'm']
    for i_mosfet_line in i_mosfet_lines:
        mosfet_line = lines[i_mosfet_line][:-1] # get line but discard newline character at the end
        mosfet_data = re.split(' ', mosfet_line)
        mosfet_name = mosfet_data[0]
        if mosfet_data[4] in get_model_information.keys(): # mosfet type is without bulk (such as nmos and pmos)
            mosfet_model_name = mosfet_data[4]
            # Assign mosfet models to mosfets
            get_model_name[mosfet_name] = mosfet_model_name
            # Delete data that is unsupported by lcapy
            del mosfet_data[4:] # Delete mosfet model information and everything after that
        else: # mosfet type is with bulk (such as nmos4 and pmos4)
            mosfet_model_name = mosfet_data[5]
            # Assign mosfet models to mosfets
            get_model_name[mosfet_name] = mosfet_model_name
            # Delete data that is unsupported by lcapy
            del mosfet_data[5:] # Delete mosfet model information and everything after that
            del mosfet_data[4] # Delete bulk node information
        # Recreate mosfet line
        lines[i_mosfet_line] = ' '.join(mosfet_data) + '\n'
    ## Switches
    i_switch_lines = [i for i, line in enumerate(lines) if line[0].casefold() == 's']
    for i_switch_line in i_switch_lines:
        switch_line = lines[i_switch_line][:-1] # get line but discard newline character at the end
        switch_data = re.split(' ', switch_line)
        switch_name = switch_data[0]
        switch_model_name = switch_data[5]
        # Add element specific information to model, since switches are not supported by lcapy
        model = get_model_information[switch_model_name]
        specific_switch_info = dict()
        specific_switch_info['Node 1'] = switch_data[1]
        specific_switch_info['Node 2'] = switch_data[2]
        specific_switch_info['Pos input'] = switch_data[3]
        specific_switch_info['Neg input'] = switch_data[4]
        model[switch_name] = specific_switch_info
        # Assign switch models to switchs
        get_model_name[switch_name] = switch_model_name
        # Delete data that is unsupported by lcapy
        # del switch_data[5] # Delete switch model information
        del switch_data[2:6]
        # Recreate switch line
        lines[i_switch_line] = ' '.join(switch_data) + '\n'

    ## Add resistors in the diode models
    
    # Delete other information
    lines = [line for line in lines if line[0] != '.']

    new_netlist = ''.join(lines)
    element_models = (get_model_information, get_model_name)
    return new_netlist, element_models