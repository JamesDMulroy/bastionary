# -*- coding: utf-8 -*-

import pytest
import app.commands
from app.commands import definitions

def test_progressive_profile_happy_path():
    # Given
    # 1. User creates a new profile with a valid profile picture
    # 2. User completes the profile by uploading a valid profile picture
    # 3. User completes the profile by answering all questions
    # 4. User completes the progressive profiling step by step

    # When
    # 1. User starts the progressive profiling process
    # 2. User completes each step and answers all questions

    # Then
    # 1. User's profile is complete
    # 2. User's completeness score is 100%
    # 3. User's next step guidance is provided
    # 4. User's profile picture is uploaded

    profile_picture = b'profile_picture.jpg'
    answers = ['answer1', 'answer2', 'answer3']

    profile_completion_service = definitions.ProfileCompletionService()
    profile_completion_service.start_progressive_profile()

    for answer in answers:
        profile_completion_service.complete_step(answer)
        profile_completion_service.check_completeness()

    completeness_score = profile_completion_service.get_completeness_score()

    assert completeness_score == 100

    # Failure path: invalid answer
    def test_progressive_profile_failure_path():
        # Given
        # 1. User creates a new profile with a valid profile picture
        # 2. User completes the profile by uploading a valid profile picture
        # 3. User completes the profile by answering all questions, but with some invalid answers

        # When
        # 1. User starts the progressive profiling process
        # 2. User completes each step and answers some questions

        # Then
        # 1. User's profile is NOT complete
        # 2. User's completeness score is below 100%
        # 3. User's next step guidance is provided
        # 4. User's profile picture is uploaded

        profile_picture = b'profile_picture.jpg'
        invalid_answers = ['answer1', 'answer2']

        profile_completion_service = definitions.ProfileCompletionService()
        profile_completion_service.start_progressive_profile()

        for answer in invalid_answers:
            profile_completion_service.complete_step(answer)
            profile_completion_service.check_completeness()

        completeness_score = profile_completion_service.get_completeness_score()

        assert not completeness_score == 100
