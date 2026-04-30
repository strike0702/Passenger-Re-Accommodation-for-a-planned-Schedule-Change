cmake_minimum_required(VERSION 3.16)
project(PassengerReaccommodation LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_executable(parser_cpp Parser/Drivers/parser.cpp)
add_executable(output_cpp Parser/Drivers/output.cpp)
add_executable(graph_to_qubo_cpp GraphQUBO/graphToQubo.cpp)
add_executable(binary_to_edges_cpp GraphQUBO/binaryToEdges.cpp)
