#from lerobot
from lerobot.utils.import_utils import register_third_party_plugins
from lerobot.robots import make_robot_from_config
from lerobot_robot_spot.lerobot_robot_spot.config_spot import SpotConfig
from lerobot_robot_spot.lerobot_robot_spot.spot import Spot
from lerobot.utils.robot_utils import precise_sleep

from multiprocessing.synchronize import Event as EventClass
from multiprocessing.connection import Connection as ConnectionClass

import time
import numpy as np

FPS = 1
ACTIONS_TO_EXECUTE = 1

def robot_loop(stop_runtime: EventClass,
               model_loaded: EventClass,
               request_reset: EventClass,
               request_pausing_movement: EventClass,
               request_manual: EventClass,
               obs_sender: ConnectionClass,
               output_receiver:ConnectionClass,
               ):
    
    register_third_party_plugins()
    robot_config = SpotConfig()
    robot: Spot = make_robot_from_config(robot_config)
    robot.connect()
    print('Robot connected')

    step = 0
    last_actions = None
    action_index = 0
    output = None

    dt = 1/FPS # Hz

    manual_mode = False

    try:
        while not stop_runtime.is_set():
            t0 = time.perf_counter()

            # wait till model is loaded
            if not model_loaded.is_set():
                continue
            
            # handle reset 
            if request_reset.is_set():
                continue

            # handle manual
            elif request_manual.is_set() or manual_mode:             
                continue                 

            # handle pause button
            elif request_pausing_movement.is_set():
                # while pausing dont move
                continue
            
            # handle policy
            elif last_actions is None or action_index >= min(ACTIONS_TO_EXECUTE, len(last_actions)):
                output = None
                try:
                    observation = robot.get_observation()
                    
                    state_keys = robot._motors_ft
                    states = np.array([observation[key] for key in state_keys])

                    cam_keys = robot._cameras_ft
                    images = {}
                    for key in cam_keys:
                        if key=="gripper_cam":
                            key_old = key
                            key = "gripper"
                            images[f"observation.images.{key}"] = observation[key_old]
                        else:
                            images[f"observation.images.{key}"] = observation[key]

                    # send obs -->
                    obs_sender.send(states)
                    obs_sender.send(images)
                    # <-- receive model output
                    while output is None:
                        if output_receiver.poll(timeout=2.0):
                            output = output_receiver.recv()
                        if stop_runtime.is_set():
                            break

                    last_actions = output["actions"]
                    action_index = 0

                    print(f"Step {step}: Predicted {len(last_actions)} actions, will execute {min(ACTIONS_TO_EXECUTE, len(last_actions))}")
                except:
                    print('Cam read error')
                    continue
            else:
                # Get current action from the sequence
                action = last_actions[action_index]
                
                # Convert action array to robot's expected format        
                action_dict = {}
                for i, action_name in enumerate(list(robot.action_features.keys())):
                    if i < len(action):
                        action_dict[action_name] = action[i]

                ## Limit x/y/z speed
                # ...

                # ### Limit roll/pitch/yaw speed
                # ...

                ### hanlde speed of base when x/y/z/roll/... is delayed

                print(action_dict)

                action_dict["arm_control"]=True  
                robot.send_action(action_dict)
                action_index += 1
                                   
            precise_sleep(max(1.0 / FPS - (time.perf_counter() - t0), 0.0))

    except KeyboardInterrupt:
        stop_runtime.set()

    robot.disconnect()
    print('Ended process Robot')