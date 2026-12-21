// Minimal Khronos OpenCL 3.0 C ABI header (zero external header package dependency)
#ifndef AR_CL_MINIMAL_H
#define AR_CL_MINIMAL_H
#include <stddef.h>
#include <stdint.h>

typedef int32_t  cl_int;
typedef uint32_t cl_uint;
typedef uint64_t cl_ulong;
typedef uint32_t cl_bool;
typedef cl_ulong cl_bitfield;
typedef cl_bitfield cl_device_type;
typedef cl_bitfield cl_mem_flags;
typedef cl_uint  cl_device_info;
typedef cl_uint  cl_program_build_info;
typedef intptr_t cl_context_properties;
typedef cl_ulong cl_queue_properties;

typedef struct _cl_platform_id*   cl_platform_id;
typedef struct _cl_device_id*     cl_device_id;
typedef struct _cl_context*       cl_context;
typedef struct _cl_command_queue* cl_command_queue;
typedef struct _cl_mem*           cl_mem;
typedef struct _cl_program*       cl_program;
typedef struct _cl_kernel*        cl_kernel;
typedef struct _cl_event*         cl_event;

#define CL_SUCCESS                     0
#define CL_FALSE                       0
#define CL_TRUE                        1
#define CL_DEVICE_TYPE_GPU             (1 << 2)
#define CL_DEVICE_TYPE_ALL             0xFFFFFFFF
#define CL_DEVICE_MAX_COMPUTE_UNITS    0x1002
#define CL_DEVICE_NAME                 0x102B
#define CL_MEM_READ_WRITE              (1 << 0)
#define CL_MEM_WRITE_ONLY              (1 << 1)
#define CL_MEM_READ_ONLY               (1 << 2)
#define CL_MEM_COPY_HOST_PTR           (1 << 5)
#define CL_PROGRAM_BUILD_LOG           0x1183

extern cl_int clGetPlatformIDs(cl_uint, cl_platform_id*, cl_uint*);
extern cl_int clGetDeviceIDs(cl_platform_id, cl_device_type, cl_uint, cl_device_id*, cl_uint*);
extern cl_int clGetDeviceInfo(cl_device_id, cl_device_info, size_t, void*, size_t*);
extern cl_context clCreateContext(const cl_context_properties*, cl_uint, const cl_device_id*, void (*)(const char*, const void*, size_t, void*), void*, cl_int*);
extern cl_command_queue clCreateCommandQueueWithProperties(cl_context, cl_device_id, const cl_queue_properties*, cl_int*);
extern cl_mem clCreateBuffer(cl_context, cl_mem_flags, size_t, void*, cl_int*);
extern cl_int clReleaseMemObject(cl_mem);
extern cl_program clCreateProgramWithSource(cl_context, cl_uint, const char**, const size_t*, cl_int*);
extern cl_int clBuildProgram(cl_program, cl_uint, const cl_device_id*, const char*, void (*)(cl_program, void*), void*);
extern cl_int clGetProgramBuildInfo(cl_program, cl_device_id, cl_program_build_info, size_t, void*, size_t*);
extern cl_kernel clCreateKernel(cl_program, const char*, cl_int*);
extern cl_int clSetKernelArg(cl_kernel, cl_uint, size_t, const void*);
extern cl_int clEnqueueNDRangeKernel(cl_command_queue, cl_kernel, cl_uint, const size_t*, const size_t*, const size_t*, cl_uint, const cl_event*, cl_event*);
extern cl_int clEnqueueReadBuffer(cl_command_queue, cl_mem, cl_bool, size_t, size_t, void*, cl_uint, const cl_event*, cl_event*);
extern cl_int clReleaseKernel(cl_kernel);
extern cl_int clReleaseProgram(cl_program);
extern cl_int clReleaseCommandQueue(cl_command_queue);
extern cl_int clReleaseContext(cl_context);

#endif
