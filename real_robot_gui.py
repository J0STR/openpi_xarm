import multiprocessing

from my_scripts.robot_process import robot_loop
from my_scripts.model_process import model_loop
from my_scripts.gui_code.gui_process import gui_loop


if __name__ =="__main__":

    # model_path = "/home/jonas/coding/openpi_xarm/checkpoints/big_data_20k_steps_pi05"
    # model_config="pi05_xarm_dual"

    model_path ="/home/jonas/coding/openpi_xarm/checkpoints/stahlwille/50k"
    model_config="pi05_stahlwille"

    # model_path ="/home/jonas/coding/openpi_xarm/checkpoints/temi_pi05_v2/10000"
    # model_config="pi05_xarm_temi"
    
    stop_runtime = multiprocessing.Event()
    model_loaded = multiprocessing.Event()
    request_sound_record = multiprocessing.Event()
    request_robot_reset = multiprocessing.Event()
    request_pausing_movement = multiprocessing.Event()
    request_pausing_movement.set()
    request_manual = multiprocessing.Event()

    obs_receiver, obs_sender = multiprocessing.Pipe()
    output_receiver, output_sender = multiprocessing.Pipe()
    prompt_receiver, prompt_sender = multiprocessing.Pipe()


    process_robot = multiprocessing.Process(target=robot_loop, args=(stop_runtime,
                                                                     model_loaded,
                                                                     request_robot_reset,
                                                                     request_pausing_movement,
                                                                     request_manual,
                                                                     obs_sender,
                                                                     output_receiver,
                                                                     ))
    process_robot.start()


    process_model = multiprocessing.Process(target=model_loop, args=(stop_runtime,
                                                                     model_loaded,
                                                                     request_pausing_movement,
                                                                     obs_receiver,
                                                                     prompt_receiver,
                                                                     output_sender,
                                                                     model_config,
                                                                     model_path
                                                                     ))
    process_model.start()


    process_gui = multiprocessing.Process(target=gui_loop, args=(stop_runtime,
                                                                 request_sound_record,
                                                                request_robot_reset,
                                                                request_pausing_movement,
                                                                request_manual,
                                                                prompt_sender))
    process_gui.start()
    
    try:
        process_robot.join()
        process_model.join()
    except KeyboardInterrupt:
        process_robot.join(timeout=5)
        process_model.join(timeout=5)

    process_gui.join()