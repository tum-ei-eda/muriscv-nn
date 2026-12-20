/*
 * Copyright (C) 2026 Chair of Electronic Design Automation, TUM
 *
 * SPDX-License-Identifier: Apache-2.0
 *
 * Licensed under the Apache License, Version 2.0 (the License); you may
 * not use this file except in compliance with the License.
 * You may obtain a copy of the License at
 *
 * www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing, software
 * distributed under the License is distributed on an AS IS BASIS, WITHOUT
 * WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
 * See the License for the specific language governing permissions and
 * limitations under the License.
 */

/* Checks the RVV requantize helpers against the scalar muriscv_nn_requantize for every shift in [-31, 30]. */

#include <muriscv_nn_support_functions.h>
#include <unity.h>

void setUp(void) { /* set stuff up here */ }

void tearDown(void) { /* clean stuff up here */ }

#if defined(USE_VEXT) && !defined(MURISCV_NN_USE_SINGLE_ROUNDING)

#define NUM_VALUES 16

/* Accumulator-like values of both signs and different magnitudes. */
static const int32_t base_values[NUM_VALUES] =
    {0, 1, -1, 2, -2, 3, -3, 100, -100, 12345, -12345, 0x10000, -0x10000, 0x123456, -0x123456, 0x3FFFFFFF};

/* Multipliers as produced by QuantizeMultiplier, i.e. in [2^30, 2^31). */
static const int32_t multipliers[] = {0x40000000, 0x5A82799A, 0x7FFFFFFF};

/* Keep val << LEFT_SHIFT(shift) inside int32, as the reference requires. */
static void make_values(int32_t *values, const int32_t shift)
{
    for (int i = 0; i < NUM_VALUES; i++)
    {
        values[i] = base_values[i] / (1 << LEFT_SHIFT(shift));
    }
}

void requantize_vec_muriscv_nn_requantize(void)
{
    int32_t values[NUM_VALUES];
    int32_t result[NUM_VALUES];

    for (size_t m = 0; m < sizeof(multipliers) / sizeof(multipliers[0]); m++)
    {
        for (int32_t shift = -31; shift <= 30; shift++)
        {
            make_values(values, shift);
            for (size_t i = 0; i < NUM_VALUES;)
            {
                size_t vl = vsetvl_e32m8(NUM_VALUES - i);
                vint32m8_t v = vle32_v_i32m8(&values[i], vl);
                vse32_v_i32m8(&result[i], muriscv_nn_requantize_vec(v, multipliers[m], shift, vl), vl);
                i += vl;
            }
            for (int i = 0; i < NUM_VALUES; i++)
            {
                TEST_ASSERT_EQUAL_INT32(muriscv_nn_requantize(values[i], multipliers[m], shift), result[i]);
            }
        }
    }
}

void requantize_vint32m4_muriscv_nn_requantize(void)
{
    int32_t values[NUM_VALUES];
    int32_t result[NUM_VALUES];

    for (size_t m = 0; m < sizeof(multipliers) / sizeof(multipliers[0]); m++)
    {
        for (int32_t shift = -31; shift <= 30; shift++)
        {
            make_values(values, shift);
            for (size_t i = 0; i < NUM_VALUES;)
            {
                size_t vl = vsetvl_e32m4(NUM_VALUES - i);
                vint32m4_t v = vle32_v_i32m4(&values[i], vl);
                vse32_v_i32m4(&result[i], muriscv_nn_requantize_vint32m4(v, multipliers[m], shift, vl), vl);
                i += vl;
            }
            for (int i = 0; i < NUM_VALUES; i++)
            {
                TEST_ASSERT_EQUAL_INT32(muriscv_nn_requantize(values[i], multipliers[m], shift), result[i]);
            }
        }
    }
}

void requantize_vint32m2_muriscv_nn_requantize(void)
{
    int32_t values[NUM_VALUES];
    int32_t result[NUM_VALUES];

    for (size_t m = 0; m < sizeof(multipliers) / sizeof(multipliers[0]); m++)
    {
        for (int32_t shift = -31; shift <= 30; shift++)
        {
            make_values(values, shift);
            for (size_t i = 0; i < NUM_VALUES;)
            {
                size_t vl = vsetvl_e32m2(NUM_VALUES - i);
                vint32m2_t v = vle32_v_i32m2(&values[i], vl);
                vint32m2_t mult = vmv_v_x_i32m2(multipliers[m], vl);
                vint32m2_t shft = vmv_v_x_i32m2(shift, vl);
                vse32_v_i32m2(&result[i], muriscv_nn_requantize_vint32m2(v, mult, shft, vl), vl);
                i += vl;
            }
            for (int i = 0; i < NUM_VALUES; i++)
            {
                TEST_ASSERT_EQUAL_INT32(muriscv_nn_requantize(values[i], multipliers[m], shift), result[i]);
            }
        }
    }
}

#else

void requantize_vec_muriscv_nn_requantize(void) { TEST_IGNORE_MESSAGE("needs USE_VEXT"); }

void requantize_vint32m4_muriscv_nn_requantize(void) { TEST_IGNORE_MESSAGE("needs USE_VEXT"); }

void requantize_vint32m2_muriscv_nn_requantize(void) { TEST_IGNORE_MESSAGE("needs USE_VEXT"); }

#endif

int main(void)
{
    UNITY_BEGIN();

    RUN_TEST(requantize_vec_muriscv_nn_requantize);
    RUN_TEST(requantize_vint32m4_muriscv_nn_requantize);
    RUN_TEST(requantize_vint32m2_muriscv_nn_requantize);

#if defined(__riscv) || defined(__riscv__)
    /* If an error occurred make sure the simulator fails so CTest can detect that. */
    int failures = UNITY_END();
    if (failures != 0)
    {
        __asm__ volatile("unimp");
    }
    return failures;
#else
    return UNITY_END();
#endif
}
